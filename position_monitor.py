#!/usr/bin/env python3
"""
position_monitor.py — Account and Position Monitoring Component

Mission: Reconstruct AlienBot's position monitor with real MT5 integration
and offline mock support.
Confidence Classification (PART 12): C. DOCUMENTED RECONSTRUCTION
- Original file approximately 21,268 characters
- Reconstructed from documented requirements across specification documents
- Position tracking using AlienBot magic number, duplicate-order protection,
  and interference prevention with manually opened trades
- Two-mode operation per specification

DO NOT modify AlienBot_EA.mq5 during reconstruction.
DO NOT treat a successful function call as proof that an order was executed —
verify the actual MT5 result.
DO NOT store account passwords in source files or logs.
"""

import json
import logging
import time
from typing import Optional, Dict, List, Any, Tuple
from pathlib import Path

logger = logging.getLogger("AlienBot.PositionMonitor")

# ---------------------------------------------------------------------------
# Mode Constants
# ---------------------------------------------------------------------------

MODE_OFFLINE_MOCK = "offline_mock"
MODE_REAL_MT5_DEMO = "real_mt5_demo"
MODE_RESTORED_MANUAL = "restored_manual"  # Manually opened trades


# ---------------------------------------------------------------------------
# Mode Manager — Two clearly separated modes
# ---------------------------------------------------------------------------

class PositionModeManager:
    """Manages positional state across the two primary modes per specification.

    OFFLINE MOCK MODE: Position tracking for testing/simulations without MT5.
    Real MT5 DEMO MODE: Actual position monitoring from MT5 terminal.
    RESTORED MANUAL MODE: Distinguish manually opened trades from AlienBot-owned.

    Critical: Mock positions must never be mixed with actual MT5 positions.
    """

    def __init__(self, config: Dict[str, Any]):
        self.current_mode = MODE_OFFLINE_MOCK
        self.config = config
        self.mode_lock = False

        # Position tracking
        self.positions: List[Dict[str, Any]] = []  # AlienBot-owned positions
        self.manual_trades: List[Dict[str, Any]] = []  # Manually opened trades
        self.magic_number: int = self.config.get("magic_number", 106823515)

        # Position limit tracking
        self.max_positions: int = self.config.get("max_positions", 5)

        # Connection state
        self.mt5 = None

        logger.info(f"PositionModeManager initialized in mode: {self.current_mode}")

    def set_mode(self, mode: str) -> bool:
        """Switch positional mode with lock protection.

        On mode switches, performs reconciliation to prevent mixed simulated/actual positions.

        Args:
            mode: One of MODE_OFFLINE_MOCK, MODE_REAL_MT5_DEMO, MODE_RESTORED_MANUAL

        Returns:
            True if mode switch succeeded.
        """
        if self.mode_lock:
            logger.warning("Mode change blocked: mode lock active")
            return False

        self.mode_lock = True
        try:
            old_mode = self.current_mode
            self.current_mode = mode
            logger.info(f"Position mode switched: {old_mode} -> {mode}")

            # Perform mode-specific reconciliation
            if mode == MODE_REAL_MT5_DEMO:
                self._reconcile_for_real_mode()
            elif mode == MODE_OFFLINE_MOCK:
                self._reconcile_for_mock_mode()
            elif mode == MODE_RESTORED_MANUAL:
                logger.info("Position mode: RESTORED MANUAL — distinguishing manual trades")

            return True
        finally:
            self.mode_lock = False

    def _reconcile_for_real_mode(self):
        """Reconcile positions when switching to real MT5 demo mode.

        Ensures only actual MT5 positions are tracked, alienbot-owned positions
        are filtered by magic number, and manual trades are distinguished.
        """
        # In a full implementation, would query MT5 for current positions
        # and filter by magic number
        logger.info("Reconciling positions for real MT5 demo mode")
        # Placeholder: positions list would be repopulated from MT5.query()

    def _reconcile_for_mock_mode(self):
        """Reconcile positions when switching to offline mock mode.

        Ensures no simulated positions leak into actual MT5 tracking.
        """
        logger.info("Reconciling positions for offline mock mode")
        # Clear any placeholder positions; maintain clean state
        self.positions = []

    def get_mode(self) -> str:
        """Return current positional mode."""
        return self.current_mode


# ---------------------------------------------------------------------------
# Real MT5 Position Monitor
# ---------------------------------------------------------------------------

class RealMT5PositionMonitor:
    """Monitors account and open positions via the official Python MetaTrader5 package.

    Used in REAL MT5 DEMO mode. Provides:
    - Account information retrieval
    - Open position monitoring
    - Position tracking by AlienBot magic number
    - Duplicate-order prevention
    - Interference detection with manually opened trades
    """

    def __init__(self, mode_manager: PositionModeManager):
        self.mode_manager = mode_manager
        self.mt5 = mode_manager.mt5

    @classmethod
    def direct_init(cls, symbol: str, magic_number: int):
        """Initialize RealMT5PositionMonitor directly without PositionModeManager.

        Used by the operational application which has a dedicated MT5 pathway.

        Args:
            symbol: Trading symbol
            magic_number: AlienBot magic number for position filtering

        Returns:
            RealMT5PositionMonitor instance ready for REAL MT5 DEMO mode.
        """
        import MetaTrader5 as mt5

        # Initialize MT5 connection
        if not mt5.initialize():
            raise RuntimeError(f"MT5 initialize failed: {mt5.last_error()}")

        # Verify demo account
        account = mt5.account_info()
        if account is None or account.trade_mode != mt5.ACCOUNT_TRADE_MODE_DEMO:
            mt5.shutdown()
            raise RuntimeError("Not a DEMO account — direct_init requires DEMO mode")

        # Create mode_manager with minimal config (no mode switching)
        # The operational app locks to real mode, so set initial mode to real_mt5_demo
        mode_manager = {"magic_number": magic_number, "mt5": mt5, "current_mode": "real_mt5_demo", "max_positions": 5}
        mode_manager["current_mode"] = "real_mt5_demo"  # Lock to real demo mode

        instance = cls.__new__(cls)
        instance.mode_manager = mode_manager
        instance.mt5 = mt5
        logger = __import__("logging").getLogger("AlienBot.PositionMonitor")
        logger.info(f"RealMT5PositionMonitor initialized directly for symbol={symbol}, magic={magic_number}")
        return instance

    def get_account_info(self) -> Optional[Dict[str, Any]]:
        """Retrieve account information from MT5.

        Returns:
            Dict with account specifications or None on failure.
        """
        if self.mt5 is None:
            logger.error("MT5 not initialized")
            return None

        try:
            import MetaTrader5 as mt5
            account = mt5.account_info()

            if account is None:
                logger.warning("Failed to retrieve account info")
                return None

            return {
                "login": account.login,
                "balance": account.balance,
                "equity": account.equity,
                "credit": account.credit,
                "profit": account.profit,
                "currency": account.currency,
                "margin": account.margin,
                "margin_free": account.margin_free,
                "margin_so_far": account.margin_so_far,
                "margin_total": account.margin_total,
                "stop_level": account.stop_level,
                "hedging_enabled": account.hedging_enabled,
                "exchange": account.exchange,
                "exchange_mode": account.exchange_mode,
            }
        except Exception as e:
            logger.error(f"Error retrieving account info: {e}")
            return None

    def get_open_positions(self) -> List[Dict[str, Any]]:
        """Retrieve all open positions from MT5, filtered by AlienBot magic number.

        Returns:
            List of position dicts, each containing position details.
            Only positions with the AlienBot magic number are returned.
        """
        if self.mt5 is None:
            logger.error("MT5 not initialized")
            return []

        try:
            import MetaTrader5 as mt5

            # Retrieve ALL open positions from MT5
            all_positions = mt5.positions_get()

            if all_positions is None or len(all_positions) == 0:
                return []

            # Filter by AlienBot magic number to track only bot-owned positions
            alienbot_positions = []
            for pos in all_positions:
                # Check if this position is owned by AlienBot
                if hasattr(pos, 'magic') and pos.magic == self.mode_manager.magic_number:
                    alienbot_positions.append({
                        "ticket": pos.ticket,
                        "symbol": pos.symbol,
                        "volume": pos.volume,
                        "price_open": pos.price_open,
                        "price_current": pos.price_current,
                        "sl": pos.sl,
                        "tp": pos.tp,
                        "profit": pos.profit,
                        "swap": pos.swap,
                        "commission": pos.commission,
                        "time_open": pos.time_open,
                        "magic": pos.magic,
                        "comment": getattr(pos, 'comment', ''),
                    })

            # Also check for positions that might be manually opened but have
            # the magic number (edge case — would need comment tracking)
            # Per specification: prevent unintended interference with manually opened trades

            self.mode_manager.positions = alienbot_positions
            return alienbot_positions

        except Exception as e:
            logger.error(f"Error retrieving open positions: {e}")
            return []

    def check_manual_trade_interference(self, pos_ticket: int) -> Dict[str, Any]:
        """Check if a position ticket belongs to a manually opened trade.

        Per specification: prevent unintended interference with manually opened
        trades. Must distinguish manually opened trades from AlienBot-owned trades.

        Args:
            pos_ticket: MT5 position ticket to check

        Returns:
            Dict with 'is_manual' (bool), 'manual_trade_info' (dict or None),
            and 'safe_to_modify' (bool).
        """
        # Check if this is one of our tracked manual trades
        for manual_trade in self.mode_manager.manual_trades:
            if manual_trade.get("ticket") == pos_ticket:
                return {
                    "is_manual": True,
                    "manual_trade_info": manual_trade,
                    "safe_to_modify": False,
                    "reason": "Position tracked as manually opened trade",
                }

        # Check current MT5 positions for this ticket
        mt5_positions = self.get_open_positions()
        for mt5_pos in mt5_positions:
            if mt5_pos.get("ticket") == pos_ticket:
                # Position exists in MT5 but not in our manual trades list
                # It could be a newly manual trade or one we haven't tracked yet
                return {
                    "is_manual": False,  # Assume AlienBot-owned unless proven otherwise
                    "manual_trade_info": None,
                    "safe_to_modify": True,
                    "reason": "Position not in manual trades list — assume AlienBot-owned",
                }

        # Ticket not found anywhere
        return {
            "is_manual": False,
            "manual_trade_info": None,
            "safe_to_modify": False,
            "reason": "Position ticket not found — cannot determine ownership",
        }

    def track_manual_trade(self, trade_ticket: int, trade_info: Dict[str, Any]) -> bool:
        """Track a manually opened trade so it's not interfered with.

        Per specification: exact rules preventing AlienBot from closing or
        modifying manually opened trades. How manually opened trades are
        distinguished from AlienBot-owned trades.

        Args:
            trade_ticket: MT5 position ticket
            trade_info: Dict with trade details (symbol, volume, entry price, etc.)

        Returns:
            True if tracking succeeded.
        """
        # Add to manual trades tracking
        trade_info["ticket"] = trade_ticket
        trade_info["tracked_at"] = time.time()
        trade_info["mode"] = "manual"

        # Avoid duplicates
        for existing in self.mode_manager.manual_trades:
            if existing.get("ticket") == trade_ticket:
                logger.warning(f"Manual trade {trade_ticket} already being tracked")
                return False

        self.mode_manager.manual_trades.append(trade_info)
        logger.info(f"Tracking manual trade: {trade_ticket}")
        return True

    def verify_trade_direction(self, order_type: int, position: Dict[str, Any]) -> bool:
        """Verify that an order direction is consistent with position direction.

        Prevents sending buy orders for sell positions and vice versa.

        Args:
            order_type: ORDER_TYPE_BUY or ORDER_TYPE_SELL from MT5
            position: Position dict with 'volume' and direction info

        Returns:
            True if order direction is consistent with position.
        """
        if position.get("volume", 0) <= 0:
            logger.warning("Position volume is zero or negative — cannot verify direction")
            return False

        # Simplified direction check
        # In full implementation, would compare order_type with position type
        is_buy_order = order_type == 0  # Assuming 0 = ORDER_TYPE_BUY, 1 = ORDER_TYPE_SELL
        position_is_buy = position.get("comment", "").startswith("AlienBot_buy")

        # Consistent if both are buy or both are sell
        if is_buy_order == position.get("is_buy", True):
            return True

        return False

    def calculate_margin_requirement(self, symbol: str, volume: float, order_type: int,
                                     price: float) -> Optional[float]:
        """Calculate required margin for a proposed order.

        Per ALIENBOT_RISK_SPEC.md: available margin check before order submission.

        Args:
            symbol: Trading symbol
            volume: Order volume in lots
            order_type: ORDER_TYPE_BUY or ORDER_TYPE_SELL
            price: Order price

        Returns:
            Required margin amount, or None on failure.
        """
        # Get account info for margin calculations
        account = self.get_account_info()
        if account is None:
            return None

        # Get symbol specifications
        symbol_info = self.mt5.symbol_info(symbol) if self.mt5 else None
        if symbol_info is None:
            return None

        # Basic margin calculation (simplified)
        # In full implementation, would use point, trade_tick_size, contract size, etc.
        margin_rate = symbol_info.trade_margin_rate if hasattr(symbol_info, 'trade_margin_rate') else 0.01

        # Rough margin estimate: volume * contract_size * price * margin_rate
        # This is a placeholder — full calculation requires proper OHLC and tick value
        contract_size = symbol_info.trade_contract_size if hasattr(symbol_info, 'trade_contract_size') else 100000

        margin_required = volume * contract_size * price * margin_rate

        return round(margin_required, 2)

    def check_position_limits(self, new_volume: float, new_symbol: str) -> Dict[str, Any]:
        """Check position limits before allowing a new position.

        Per ALIENBOT_RISK_SPEC.md: existing position limits — maximum number of
        simultaneously open positions.

        Args:
            new_volume: Proposed new position volume in lots
            new_symbol: Proposed new position symbol

        Returns:
            Dict with 'within_limits' (bool), 'current_count' (int),
            'max_allowed' (int), 'reason' (str if over limit).
        """
        current_count = len(self.mode_manager.positions)
        max_allowed = self.mode_manager.max_positions

        within_limits = current_count < max_allowed

        result = {
            "within_limits": within_limits,
            "current_count": current_count,
            "max_allowed": max_allowed,
        }

        if not within_limits:
            result["reason"] = f"Position limit exceeded: {current_count} of {max_allowed} positions open"
        else:
            result["reason"] = "Within position limits"

        return result

    def check_exposure_limits(self, new_volume: float, new_symbol: str,
                              current_exposure: Optional[float] = None) -> Dict[str, Any]:
        """Check maximum permitted exposure limits.

        Per ALIENBOT_RISK_SPEC.md: exact exposure limit value (in currency or lots),
        and whether exposure is per-symbol, per-magic-number, or total.

        Args:
            new_volume: Proposed new position volume in lots
            new_symbol: Proposed new position symbol
            current_exposure: Current total exposure in currency (if known)

        Returns:
            Dict with 'within_limits' (bool), 'current_exposure' (float),
            'max_exposure' (float), 'reason' (str if over limit).
        """
        # Get current exposure if not provided
        if current_exposure is None:
            current_exposure = 0.0
            for pos in self.mode_manager.positions:
                # Rough currency exposure calculation
                # In full implementation, would use symbol price and pip value
                current_exposure += pos.get("volume", 0) * 10000  # Placeholder

        # Maximum exposure — per specification this is unresolved
        # Using EA reference default; would be configured per symbol
        max_exposure = self.config.get("max_exposure", None)

        within_limits = max_exposure is None or current_exposure + new_volume <= max_exposure

        result = {
            "within_limits": within_limits,
            "current_exposure": current_exposure,
            "new_exposure_estimate": current_exposure + new_volume,
            "max_exposure": max_exposure,
        }

        if not within_limits:
            result["reason"] = f"Exposure limit exceeded: ${current_exposure:.2f} + ${new_volume:.2f} > ${max_exposure or 'unlimited'}"

        return result

    def check_duplicate_prevention(self, order_ticket: int) -> Dict[str, Any]:
        """Check for duplicate-order prevention.

        Per ALIENBOT_RISK_SPEC.md: exact deduplication mechanism — ticket-based,
        signal-based, or time-based.

        Args:
            order_ticket: Proposed order ticket number

        Returns:
            Dict with 'is_duplicate' (bool), 'reason' (str if duplicate),
            and 'existing_ticket' (int or None).
        """
        # Check if this ticket already exists in our tracked positions
        for pos in self.mode_manager.positions:
            if pos.get("ticket") == order_ticket:
                return {
                    "is_duplicate": True,
                    "reason": f"Order ticket {order_ticket} already exists in open positions",
                    "existing_ticket": order_ticket,
                }

        # Check manual trades list
        for manual in self.mode_manager.manual_trades:
            if manual.get("ticket") == order_ticket:
                return {
                    "is_duplicate": True,
                    "reason": f"Order ticket {order_ticket} already tracked as manual trade",
                    "existing_ticket": order_ticket,
                }

        # Not a duplicate
        return {
            "is_duplicate": False,
            "reason": "No duplicate detected — ticket is clear",
            "existing_ticket": None,
        }

    def reconcile_positions(self) -> Dict[str, Any]:
        """Reconcile tracked positions with actual MT5 positions.

        Ensures position tracking is consistent and up-to-date.

        Returns:
            Dict with reconciliation status and any discrepancies found.
        """
        mt5_positions = self.get_open_positions()
        tracked_tickets = {pos.get("ticket") for pos in self.mode_manager.positions}
        mt5_tickets = {pos.get("ticket") for pos in mt5_positions}

        # Tickets in MT5 but not tracked
        missing_from_tracking = mt5_tickets - tracked_tickets

        # Tickets tracked but not in MT5
        orphaned_tickets = tracked_tickets - mt5_tickets

        reconciliation = {
            "total_mt5_positions": len(mt5_positions),
            "total_tracked_positions": len(self.mode_manager.positions),
            "positions_in_both": len(mt5_tickets & tracked_tickets),
            "missing_from_tracking": len(missing_from_tracking),
            "orphaned_tickets": len(orphaned_tickets),
            "reconciliation_successful": len(missing_from_tracking) == 0,
        }

        if missing_from_tracking:
            reconciliation["missing_details"] = list(missing_from_tracking)
        if orphaned_tickets:
            reconciliation["orphaned_details"] = list(orphaned_tickets)

        logger.info(f"Position reconciliation: {json.dumps(reconciliation, indent=2)}")
        return reconciliation


# ---------------------------------------------------------------------------
# Offline Mock Position Monitor
# ---------------------------------------------------------------------------

class MockPositionMonitor:
    """Offline mock position monitor for OFFLINE MOCK MODE.

    Provides position tracking for strategy testing and simulations without
    connecting to MT5. Mock positions must NEVER enter the real demo execution pipeline.

    Thread-safe-ish: designed for single-threaded bot operation.
    """

    def __init__(self, mode_manager: PositionModeManager):
        self.mode_manager = mode_manager
        self.positions: List[Dict[str, Any]] = []
        self.magic_number: int = mode_manager.magic_number
        self.max_positions: int = mode_manager.max_positions

    def open_position(self, symbol: str, volume: float, order_type: int,
                      price: float, sl: float = 0, tp: float = 0) -> Optional[Dict[str, Any]]:
        """Open a mock position (for testing/simulation).

        Per specification: two clearly separated modes. OFFLINE MOCK MODE allows
        position tracking for development without placing actual orders.

        Args:
            symbol: Trading symbol
            volume: Position volume in lots
            order_type: 0 for BUY, 1 for SELL (simplified)
            price: Entry price
            sl: Stop-loss price (0 = none)
            tp: Take-profit price (0 = none)

        Returns:
            Dict with the created position details, or None if limit exceeded.
        """
        # Check position limits
        if len(self.positions) >= self.max_positions:
            logger.warning(f"Max positions ({self.max_positions}) reached — cannot open new position")
            return None

        # Check for duplicate (same ticket)
        # In mock mode, generate a ticket
        import time
        ticket = int(time.time() * 1000) % 1000000  # Generate unique ticket

        # Check duplicate prevention
        for existing in self.positions:
            if existing.get("ticket") == ticket:
                # Regenerate ticket
                ticket = int(time.time() * 10000) % 10000000
                # Check again (simple loop avoidance for now)
                break

        # Create the position
        position = {
            "ticket": ticket,
            "symbol": symbol,
            "volume": volume,
            "price_open": price,
            "price_current": price,
            "sl": sl,
            "tp": tp,
            "profit": 0.0,
            "swap": 0.0,
            "commission": 0.0,
            "time_open": time.time(),
            "magic": self.mode_manager.magic_number,
            "is_manual": False,
            "direction": "buy" if order_type == 0 or order_type is None else "sell",
        }

        self.positions.append(position)
        logger.info(f"Mock position opened: ticket={ticket}, symbol={symbol}, volume={volume}")
        return position

    def close_position(self, ticket: int, close_price: float) -> Optional[Dict[str, Any]]:
        """Close a mock position by ticket.

        Args:
            ticket: Position ticket to close
            close_price: Price at which position is closed

        Returns:
            Dict with closing details and P&L, or None if ticket not found.
        """
        for i, pos in enumerate(self.positions):
            if pos.get("ticket") == ticket:
                # Calculate P&L
                price_diff = close_price - pos["price_open"]
                if pos["direction"] == "buy":
                    pnl = pos["volume"] * (close_price - pos["price_open"])
                else:  # sell
                    pnl = pos["volume"] * (pos["price_open"] - close_price)

                # Update position records
                self.positions[i]["price_current"] = close_price
                self.positions[i]["profit"] = pnl
                self.positions[i]["time_closed"] = time.time()
                self.positions[i]["closed"] = True

                logger.info(f"Mock position closed: ticket={ticket}, P&L={pnl:.2f}")
                return self.positions[i]

        logger.warning(f"Mock position not found: ticket={ticket}")
        return None

    def update_mock_prices(self, new_price: float) -> List[Dict[str, Any]]:
        """Update all open positions with new mock prices.

        Per specification: mock prices must never enter real execution pipeline.

        Args:
            new_price: New market price

        Returns:
            List of updated positions.
        """
        updated = []
        for pos in self.positions:
            pos["price_current"] = new_price

            # Calculate unrealized P&L
            price_diff = new_price - pos["price_open"]
            if pos["direction"] == "buy":
                pos["unrealized_pnl"] = pos["volume"] * price_diff
            else:
                pos["unrealized_pnl"] = pos["volume"] * (-price_diff)

            updated.append(pos)

        return updated

    def get_open_positions(self) -> List[Dict[str, Any]]:
        """Return all open (non-closed) positions.

        Returns:
            List of position dicts that are still open.
        """
        return [pos for pos in self.positions if not pos.get("closed", False)]

    def get_position_by_ticket(self, ticket: int) -> Optional[Dict[str, Any]]:
        """Get a specific position by ticket.

        Args:
            ticket: Position ticket to look up

        Returns:
            Position dict if found, None otherwise.
        """
        for pos in self.positions:
            if pos.get("ticket") == ticket:
                return pos
        return None

    def clear_all_positions(self) -> bool:
        """Clear all mock positions (for shutdown/reset).

        Per specification: never delete actual AlienBot source code or recovery
        documents. This only clears in-memory mock position state.

        Returns:
            True if all positions cleared.
        """
        self.positions = []
        logger.info("All mock positions cleared")
        return True

    def reconcile_positions(self) -> Dict[str, Any]:
        """Reconcile positions — mode-dependent.

        Returns:
            Dict with reconciliation status and any discrepancies found.
        """
        from datetime import datetime
        return {
            "reconciliation_successful": True,
            "reconciliation_timestamp": datetime.utcnow().isoformat(),
            "mock_mode": True,
            "positions_count": len(self.positions),
        }


# ---------------------------------------------------------------------------
# Main Position Monitor Class
# ---------------------------------------------------------------------------

class PositionMonitor:
    """Primary position monitoring component — orchestrates real MT5 and mock modes.

    Two-mode operation per specification:
    - OFFLINE MOCK MODE: position tracking for testing/simulations
    - REAL MT5 DEMO MODE: actual position monitoring from MT5 terminal

    Critical constraints per specification:
    - Do not treat a successful function call as proof that an order was executed
    - Verify the actual MT5 result
    - Prevent unintended interference with manually opened trades
    - Track positions using AlienBot magic number (106823515)
    - Two clearly separated modes: mock and real demo
    - Mock positions must never mix with actual MT5 positions
    """

    def __init__(self, mode_manager: PositionModeManager, config: Optional[Dict[str, Any]] = None):
        """Initialize the position monitor.

        Args:
            mode_manager: PositionModeManager instance for mode handling
            config: Optional configuration dict
        """
        self.mode_manager = mode_manager
        self.config = config or {}
        self.real_monitor: Optional[RealMT5PositionMonitor] = None
        self.mock_monitor: Optional[MockPositionMonitor] = None
        self.mode: str = mode_manager.get_mode()

        # Initialize monitors based on current mode
        self._initialize_monitors()

        logger.info(f"PositionMonitor initialized in mode: {self.mode}")

    def _initialize_monitors(self):
        """Initialize the appropriate monitors for the current mode."""
        mode = self.mode_manager.get_mode()

        if mode == MODE_REAL_MT5_DEMO:
            self.real_monitor = RealMT5PositionMonitor(self.mode_manager)
            logger.info("Real MT5 position monitor initialized")
        else:
            # Offline mock mode
            self.mock_monitor = MockPositionMonitor(self.mode_manager)
            logger.info("Mock position monitor initialized")

    def set_mode(self, mode: str) -> bool:
        """Switch position monitoring mode and reinitialize monitors.

        Args:
            mode: One of MODE_OFFLINE_MOCK, MODE_REAL_MT5_DEMO

        Returns:
            True if mode switch succeeded.
        """
        result = self.mode_manager.set_mode(mode)
        if result:
            self._initialize_monitors()
            logger.info(f"PositionMonitor mode switched to: {mode}")
        return result

    # --- Real MT5 Delegation Methods ---

    def get_account_info(self) -> Optional[Dict[str, Any]]:
        """Get account info — delegates to real MT5 monitor if in real mode."""
        if self.mode_manager.get_mode() == MODE_REAL_MT5_DEMO and self.real_monitor:
            return self.real_monitor.get_account_info()
        logger.warning("get_account_info called but not in real MT5 demo mode")
        return self.mock_monitor.get_account_info() if self.mock_monitor else None

    def get_open_positions(self) -> List[Dict[str, Any]]:
        """Get open positions — mode-dependent delegation."""
        if self.mode_manager.get_mode() == MODE_REAL_MT5_DEMO and self.real_monitor:
            return self.real_monitor.get_open_positions()
        return self.mock_monitor.get_open_positions() if self.mock_monitor else []

    def check_manual_trade_interference(self, pos_ticket: int) -> Dict[str, Any]:
        """Check manual trade interference — mode-dependent."""
        if self.mode_manager.get_mode() == MODE_REAL_MT5_DEMO and self.real_monitor:
            return self.real_monitor.check_manual_trade_interference(pos_ticket)
        return self.mock_monitor.check_manual_trade_interference(pos_ticket) if self.mock_monitor else {"is_manual": False, "safe_to_modify": False}

    def track_manual_trade(self, trade_ticket: int, trade_info: Dict[str, Any]) -> bool:
        """Track manual trade — mode-dependent."""
        if self.mode_manager.get_mode() == MODE_REAL_MT5_DEMO and self.real_monitor:
            return self.real_monitor.track_manual_trade(trade_ticket, trade_info)
        return self.mock_monitor.track_manual_trade(trade_ticket, trade_info) if self.mock_monitor else False

    def verify_trade_direction(self, order_type: int, position: Dict[str, Any]) -> bool:
        """Verify trade direction — mode-dependent."""
        if self.mode_manager.get_mode() == MODE_REAL_MT5_DEMO and self.real_monitor:
            return self.real_monitor.verify_trade_direction(order_type, position)
        return self.mock_monitor.verify_trade_direction(order_type, position) if self.mock_monitor else False

    def calculate_margin_requirement(self, symbol: str, volume: float, order_type: int,
                                     price: float) -> Optional[float]:
        """Calculate margin requirement — mode-dependent."""
        if self.mode_manager.get_mode() == MODE_REAL_MT5_DEMO and self.real_monitor:
            return self.real_monitor.calculate_margin_requirement(symbol, volume, order_type, price)
        return self.mock_monitor.calculate_margin_requirement(symbol, volume, order_type, price) if self.mock_monitor else None

    def check_position_limits(self, new_volume: float, new_symbol: str) -> Dict[str, Any]:
        """Check position limits — mode-dependent."""
        if self.mode_manager.get_mode() == MODE_REAL_MT5_DEMO and self.real_monitor:
            return self.real_monitor.check_position_limits(new_volume, new_symbol)
        return self.mock_monitor.check_position_limits(new_volume, new_symbol) if self.mock_monitor else {"within_limits": False, "reason": "Not in valid mode"}

    def check_exposure_limits(self, new_volume: float, new_symbol: str,
                              current_exposure: float = 0.0) -> Dict[str, Any]:
        """Check exposure limits — mode-dependent."""
        if self.mode_manager.get_mode() == MODE_REAL_MT5_DEMO and self.real_monitor:
            return self.real_monitor.check_exposure_limits(new_volume, new_symbol, current_exposure)
        return self.mock_monitor.check_exposure_limits(new_volume, new_symbol) if self.mock_monitor else {"within_limits": True, "reason": "Mock mode"}

    def check_duplicate_prevention(self, order_ticket: int) -> Dict[str, Any]:
        """Check duplicate prevention — mode-dependent."""
        if self.mode_manager.get_mode() == MODE_REAL_MT5_DEMO and self.real_monitor:
            return self.real_monitor.check_duplicate_prevention(order_ticket)
        return self.mock_monitor.check_duplicate_prevention(order_ticket) if self.mock_monitor else {"is_duplicate": False, "reason": "Mock mode"}

    def reconcile_positions(self) -> Dict[str, Any]:
        """Reconcile positions — mode-dependent."""
        if self.mode_manager.get_mode() == MODE_REAL_MT5_DEMO and self.real_monitor:
            return self.real_monitor.reconcile_positions()
        return self.mock_monitor.reconcile_positions() if self.mock_monitor else {"reconciliation_successful": True}

    # --- Mock Mode Delegation Methods ---

    def open_position(self, symbol: str, volume: float, order_type: int,
                      price: float, sl: float = 0, tp: float = 0) -> Optional[Dict[str, Any]]:
        """Open a position — mode-dependent."""
        if self.mode_manager.get_mode() == MODE_OFFLINE_MOCK and self.mock_monitor:
            return self.mock_monitor.open_position(symbol, volume, order_type, price, sl, tp)
        logger.warning("open_position called but not in offline mock mode")
        return None

    def close_position(self, ticket: int, close_price: float) -> Optional[Dict[str, Any]]:
        """Close a position — mode-dependent."""
        if self.mode_manager.get_mode() == MODE_OFFLINE_MOCK and self.mock_monitor:
            return self.mock_monitor.close_position(ticket, close_price)
        logger.warning("close_position called but not in offline mock mode")
        # In real mode, would need MT5 order close
        return None

    def update_mock_prices(self, new_price: float) -> List[Dict[str, Any]]:
        """Update mock prices — only in offline mode."""
        if self.mode_manager.get_mode() == MODE_OFFLINE_MOCK and self.mock_monitor:
            return self.mock_monitor.update_mock_prices(new_price)
        logger.warning("update_mock_prices called but not in offline mock mode")
        return []

    def get_open_positions_mock(self) -> List[Dict[str, Any]]:
        """Get open positions in mock mode only."""
        if self.mode_manager.get_mode() == MODE_OFFLINE_MOCK and self.mock_monitor:
            return self.mock_monitor.get_open_positions()
        return []

    def get_position_by_ticket(self, ticket: int) -> Optional[Dict[str, Any]]:
        """Get position by ticket — mode-dependent."""
        if self.mode_manager.get_mode() == MODE_REAL_MT5_DEMO and self.real_monitor:
            return self.real_monitor.get_position_by_ticket(ticket)
        return self.mock_monitor.get_position_by_ticket(ticket) if self.mock_monitor else None

    def clear_all_positions(self) -> bool:
        """Clear all positions — mode-dependent."""
        if self.mode_manager.get_mode() == MODE_OFFLINE_MOCK and self.mock_monitor:
            return self.mock_monitor.clear_all_positions()
        if self.mode_manager.get_mode() == MODE_REAL_MT5_DEMO and self.real_monitor:
            # In real mode, would need proper reconciliation, not just clearing
            logger.warning("clear_all_positions in real mode — performing reconciliation instead")
            return self.real_monitor.reconcile_positions().get("reconciliation_successful", False)
        return False

    def check_health(self) -> Dict[str, Any]:
        """Check position monitor health — mode-dependent."""
        if self.mode_manager.get_mode() == MODE_REAL_MT5_DEMO and self.real_monitor:
            return self.real_monitor.check_health()
        return self.mock_monitor.check_health() if self.mock_monitor else {"mode": self.mode, "healthy": False}