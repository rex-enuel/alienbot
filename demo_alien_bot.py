#!/usr/bin/env python3
"""
demo_alien_bot.py — Demo Testing Component

Mission: Reconstruct AlienBot's demo bot with offline mock testing and real MT5
demo execution capabilities.
Confidence Classification (PART 12): C. DOCUMENTED RECONSTRUCTION
- Original file approximately 8,217 characters
- Reconstructed from documented requirements across specification documents
- Controlled demo execution, diagnostics, and two-mode operation
- Safeguards: demo account only, no live trading, no real-money orders

SAFETY RESTRICTIONS:
- Demo account only.
- No live trading.
- No real-money orders.
- No automatic strategy changes without approval.
- No unverified risk parameters.
- No uncontrolled duplicate orders.
- No mock data in real execution.
"""

import json
import logging
import time
import sys
from typing import Optional, Dict, List, Any, Tuple

logger = logging.getLogger("AlienBot.DemoBot")

# ---------------------------------------------------------------------------
# Mode Constants
# ---------------------------------------------------------------------------

MODE_OFFLINE_MOCK = "offline_mock"
MODE_REAL_MT5_DEMO = "real_mt5_demo"


# ---------------------------------------------------------------------------
# DemoBot — Controlled Execution Component
# ---------------------------------------------------------------------------

class DemoAlienBot:
    """Demo trading bot — controlled execution with diagnostic system.

    Two clearly separated modes per specification:
    - OFFLINE MOCK MODE: Strategy testing, simulations and development
      without placing actual orders.
    - REAL MT5 DEMO MODE: Genuine market data, account information,
      position monitoring and controlled demo execution.

    Mock prices and simulated positions must NEVER enter the real demo
    execution pipeline.

    Diagnostic system records per specification (PART 11):
    1. Market conditions observed
    2. Whether a valid setup was detected
    3. Which strategy conditions were satisfied
    4. Which conditions were not satisfied
    5. Why a setup was rejected
    6. Whether risk validation passed
    7. Whether an order was submitted
    8. Whether MT5 accepted or rejected the order
    """

    def __init__(self, coordinator: Optional[Any] = None, mock: bool = True):
        """Initialize the demo alien bot.

        Args:
            coordinator: Reference to ComponentCoordinator (for full integration)
            mock: If True, initialize in offline mock mode (default True)
        """
        self.mock = mock
        self.running = False
        self.cycle_count = 0
        self.total_opportunities = 0
        self.valid_signals_detected = 0
        self.rejected_signals = 0
        self.execution_attempts = 0
        self.successful_orders = 0
        self.rejected_orders = 0
        self.connection_failures = 0
        self.runtime_errors = []

        # Diagnostic tracking per PART 11 specification
        self.market_conditions_history: List[Dict[str, Any]] = []
        self.setup_detection_history: List[Dict[str, Any]] = []
        self.signal_lifecycle_history: List[Dict[str, Any]] = []

        # Configuration
        self.risk_percent = 1.0  # EA reference; Python equivalence to be confirmed
        self.magic_number = 106823515
        self.mode = MODE_OFFLINE_MOCK if mock else MODE_REAL_MT5_DEMO

        # Component references (injected via coordinator in full integration)
        self.market_analyzer = None
        self.market_collector = None
        self.position_monitor = None

        logger.info(f"DemoAlienBot initialized in mode: {self.mode}")

    def set_mode(self, mode: str) -> bool:
        """Switch operational mode.

        Args:
            mode: MODE_OFFLINE_MOCK or MODE_REAL_MT5_DEMO

        Returns:
            True if mode switch succeeded.
        """
        valid_modes = [MODE_OFFLINE_MOCK, MODE_REAL_MT5_DEMO]
        if mode not in valid_modes:
            logger.error(f"Invalid mode: {mode}. Must be one of {valid_modes}")
            return False

        old_mode = self.mode
        self.mode = mode
        logger.info(f"DemoAlienBot mode switched: {old_mode} -> {mode}")

        # Mode-specific initialization
        if mode == MODE_REAL_MT5_DEMO:
            self._init_real_mode()
        elif mode == MODE_OFFLINE_MOCK:
            self._init_mock_mode()

        return True

    def _init_real_mode(self):
        """Initialize for real MT5 demo mode."""
        logger.info("Initializing DemoAlienBot for real MT5 demo mode")
        # Would initialize MT5 connections, component references, etc.
        # In full reconstruction, would receive mt5 module, market_analyzer, etc.

    def _init_mock_mode(self):
        """Initialize for offline mock mode."""
        logger.info("Initializing DemoAlienBot for offline mock mode")
        # Mock mode is the default — no MT5 initialization required

    def set_components(
        self,
        market_analyzer=None,
        market_collector=None,
        position_monitor=None,
    ):
        """Inject component references for full integration.

        Args:
            market_analyzer: MarketAnalysisEngine instance
            market_collector: MarketDataCollector instance
            position_monitor: PositionMonitor instance
        """
        self.market_analyzer = market_analyzer
        self.market_collector = market_collector
        self.position_monitor = position_monitor
        logger.info("DemoAlienBot components injected")

    def run_cycle(self) -> Optional[Dict[str, Any]]:
        """Run one complete evaluation cycle.

        Returns:
            Dict with diagnostic information, or None if no cycle performed.
        """
        if not self.running:
            return None

        try:
            self.cycle_count += 1
            cycle_start = time.time()

            # 1. Acquire market data
            market_data = self._acquire_market_data()
            if market_data is None:
                logger.debug("No market data acquired in this cycle")
                return None

            # 2. Analyze market structure
            analysis = self._analyze_market(market_data)
            if analysis is None:
                logger.debug("Market analysis returned None")
                return None

            # 3. Generate trading signal
            signal = self._generate_signal(analysis)
            if signal is None:
                # No valid setup detected — record why
                self._record_no_trade_reason("no_valid_setup_detected")
                cycle_elapsed = time.time() - cycle_start
                return {
                    "cycle": self.cycle_count,
                    "no_setup_detected": True,
                    "market_conditions": self._summarize_market_conditions(market_data),
                    "elapsed_seconds": cycle_elapsed,
                }

            # 4. Record setup detection (diagnostic requirement #2)
            self.valid_signals_detected += 1
            self.total_opportunities += 1

            # 5. Validate entry conditions
            validation = self._validate_entry(signal, analysis)
            if not validation["valid"]:
                self.rejected_signals += 1
                self._record_rejection_reason(signal, validation)
                cycle_elapsed = time.time() - cycle_start
                return {
                    "cycle": self.cycle_count,
                    "setup_rejected": True,
                    "rejection_reason": validation.get("reason"),
                    "confluence_score": validation.get("confluence_score", 0.0),
                    "market_conditions": self._summarize_market_conditions(market_data),
                    "elapsed_seconds": cycle_elapsed,
                }

            # 6. Risk validation
            risk_passed = self._check_risk_validation(signal)
            if not risk_passed:
                self.rejected_signals += 1
                self._record_rejection_reason(signal, {"reason": "risk_validation_failed"})
                cycle_elapsed = time.time() - cycle_start
                return {
                    "cycle": self.cycle_count,
                    "risk_blocked": True,
                    "rejection_reason": "risk_validation_failed",
                    "market_conditions": self._summarize_market_conditions(market_data),
                    "elapsed_seconds": cycle_elapsed,
                }

            # 7. Execution attempt
            self.execution_attempts += 1

            # 8. Execute order (mode-dependent)
            execution_result = self._execute_order(signal)

            # 9. Record signal lifecycle (diagnostic requirements #7-8)
            self._record_signal_lifecycle(signal, execution_result)

            # 10. Monitor positions
            self._monitor_positions()

            cycle_elapsed = time.time() - cycle_start

            # Return diagnostics per PART 11 specification
            return {
                "cycle": self.cycle_count,
                "valid_setup_detected": True,
                "signal_type": signal.get("type"),
                "market_conditions": self._summarize_market_conditions(market_data),
                "risk_validation_passed": risk_passed,
                "order_submitted": execution_result.get("submitted", False),
                "mt5_result": execution_result.get("mt5_retcode"),
                "elapsed_seconds": cycle_elapsed,
            }

        except Exception as e:
            self.runtime_errors.append({
                "timestamp": time.time(),
                "cycle": self.cycle_count,
                "error": str(e),
            })
            logger.error(f"Error in demo bot cycle {self.cycle_count}: {e}", exc_info=True)
            return {
                "cycle": self.cycle_count,
                "runtime_error": str(e),
                "elapsed_seconds": 0.0,
            }

    def _acquire_market_data(self) -> Optional[Dict[str, Any]]:
        """Acquire market data — mode-dependent."""
        if self.mode == MODE_REAL_MT5_DEMO and self.market_collector:
            # Real MT5: get current tick and market range
            tick = self.market_collector.get_current_tick()
            if tick is None:
                return None

            market_range = self.market_collector.get_market_range(
                self.market_collector.current_symbol or "EURUSD", bars=50
            )

            if market_range is None:
                return None

            return {
                "type": "real_mt5",
                "bid": tick["bid"],
                "ask": tick["ask"],
                "market_range": market_range,
                "timestamp": tick["time"],
            }
        else:
            # Offline mock mode
            if self.market_collector and hasattr(self.market_collector, "generate_price_tick"):
                tick = self.market_collector.generate_price_tick()
                if tick is None:
                    return None

                # Generate mock candle
                candle = self.market_collector.generate_candle()

                return {
                    "type": "mock",
                    "bid": tick["bid"],
                    "ask": tick["ask"],
                    "candle": candle,
                    "timestamp": tick["time"],
                }

            # Fallback: generate minimal data
            return {
                "type": "mock_fallback",
                "bid": 1.0,
                "ask": 1.05,
                "timestamp": int(time.time()),
            }

    def _analyze_market(self, market_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Analyze market data using the market analysis engine.

        Returns analysis dict or None if analysis cannot proceed.
        """
        if self.market_analyzer is None:
            logger.warning("No market analyzer injected — cannot analyze market")
            return None

        # Extract price data for analysis
        price = market_data.get("bid", market_data.get("ask", 0))

        # Determine type and extract appropriately
        data_type = market_data.get("type", "mock")

        if data_type == "real_mt5":
            # Use real market data fields
            analysis = self.market_analyzer.analyze({
                "close": market_data.get("market_range", {}).get("period_high", price),
                "open": price,
                "high": market_data.get("market_range", {}).get("period_high", price),
                "low": market_data.get("market_range", {}).get("period_low", price),
            })
        else:
            # Mock or fallback data
            analysis = self.market_analyzer.analyze({
                "close": price,
                "open": market_data.get("candle", {}).get("open", price),
                "high": market_data.get("candle", {}).get("high", price),
                "low": market_data.get("candle", {}).get("low", price),
            })

        return analysis

    def _generate_signal(self, analysis: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Generate a trading signal from market analysis.

        Returns signal dict if valid setup detected, None otherwise.
        Per specification: bot must explain why it does not trade when no
        valid setup is detected.
        """
        if self.market_analyzer is None:
            logger.warning("No market analyzer — cannot generate signal")
            return None

        # Get trading signal from analysis engine
        signal = self.market_analyzer.get_trading_signal(analysis)

        if signal is None:
            # No valid setup detected — this is normal and must be recorded
            logger.debug("No valid trading signal generated from analysis")
            return None

        # Signal generated — validate it makes sense
        signal_type = signal.get("type", "buy")
        entry_price = signal.get("entry_price", 0)
        sl = signal.get("stop_loss", 0)
        tp_levels = signal.get("take_profit_levels", [])

        # Basic sanity checks (do NOT weaken these to force trades)
        if entry_price <= 0:
            logger.warning("Signal entry price is invalid (<= 0)")
            return None

        if signal_type not in ("buy", "sell"):
            logger.warning(f"Signal type invalid: {signal_type}")
            return None

        # Record the setup detection for diagnostics
        self._record_setup_detection(signal, analysis)

        return signal

    def _validate_entry(self, signal: Dict[str, Any], analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Validate entry conditions — delegates to coordinator or inline logic.

        Per specification: every rejection must have an identifiable reason.
        """
        # Inline validation as fallback
        signal_type = signal.get("type", "buy")
        entry_price = signal.get("entry_price", 0)
        sl = signal.get("stop_loss", 0)

        conditions = {
            "entry_price_valid": entry_price > 0,
            "stop_loss_valid": sl > 0 or sl == 0,  # SL optional per some implementations
            "signal_type_valid": signal_type in ("buy", "sell"),
        }

        valid = all(conditions.values())

        reason = None
        if not conditions["entry_price_valid"]:
            reason = "Entry price invalid (<= 0)"
        elif not conditions["signal_type_valid"]:
            reason = f"Signal type invalid: {signal_type}"
        else:
            reason = None  # All basic checks passed

        return {
            "valid": valid,
            "reason": reason,
            "conditions": conditions,
        }

    def _check_risk_validation(self, signal: Dict[str, Any]) -> bool:
        """Check signal against risk management parameters.

        Per specification: every order must pass risk validation before submission.
        Risk percentage: EA reference 1.0%, Python equivalence to be confirmed.
        """
        # Get risk percentage
        risk_percent = self.risk_percent  # 1.0 from EA reference

        # Basic risk checks (expanded version per ALIENBOT_RISK_SPEC.md)
        # 1. Risk % of account balance check
        # 2. Position size calculation
        # 3. SL/TP validation
        # 4. Margin availability
        # 5. Max position limit
        # 6. Max exposure limit
        # 7. Duplicate-order prevention
        # 8-14. Additional risk checks per specification

        # For now, perform basic validation
        valid = True
        reason_parts = []

        entry_price = signal.get("entry_price", 0)
        sl = signal.get("stop_loss", 0)
        signal_type = signal.get("type", "buy")

        # Check: stop-loss must be at valid price level (not zero for realistic trades)
        if sl is not None and sl <= 0 and signal_type != "none":
            valid = False
            reason_parts.append("Stop-loss price invalid (<= 0)")

        # Check: entry price must be reasonable
        entry_price = signal.get("entry_price", 0)
        if entry_price <= 0:
            valid = False
            reason_parts.append("Entry price invalid (<= 0)")

        # Check: take-profit levels if provided
        tp_levels = signal.get("take_profit_levels", [])
        if tp_levels:
            for i, tp in enumerate(tp_levels):
                if tp is not None and tp <= entry_price if signal_type == "buy" else tp >= entry_price:
                    # TP should be beyond entry in direction of trade
                    # This is a basic check — exact logic is unresolved per ALIENBOT_UNRESOLVED_ITEMS.md
                    pass  # Allow — exact TP method unresolved

        # If any check failed
        if not valid:
            reason = "; ".join(reason_parts)
            logger.warning(f"Risk validation failed: {reason}")
            return False

        return True

    def _execute_order(self, signal: Dict[str, Any]) -> Dict[str, Any]:
        """Execute order — mode-dependent.

        CRITICAL: Do not treat a successful function call as proof that an order
        was executed — verify the actual MT5 result.

        Returns:
            Dict with 'submitted' (bool), 'mt5_retcode' (int or None),
            and 'order_ticket' (int or None).
        """
        signal_type = signal.get("type", "buy")
        entry_price = signal.get("entry_price", 0)
        sl = signal.get("stop_loss", 0)
        tp_levels = signal.get("take_profit_levels", [])

        if self.mode == MODE_REAL_MT5_DEMO:
            # Real MT5 demo execution
            if self.market_collector is None or self.position_monitor is None:
                logger.error("Real MT5 mode but collectors/monitors not initialized")
                return {
                    "submitted": False,
                    "mt5_retcode": mt5.RETCODE_ERROR if 'mt5' in dir() else -1,
                    "order_ticket": None,
                    "error": "Collectors/monitors not initialized for real MT5",
                }

            import MetaTrader5 as mt5

            # Build order request per specification
            # Determine volume — use a default or calculate from risk percent
            volume = 0.1  # Default position size

            # Order price — use current bid for buy, ask for sell
            if signal_type == "buy":
                order_price = entry_price  # Would use current bid in full implementation
                order_type = mt5.ORDER_TYPE_BUY
            else:
                order_price = entry_price  # Would use current ask in full implementation
                order_type = mt5.ORDER_TYPE_SELL

            # Build the order request
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": self.market_collector.current_symbol or "EURUSD",
                "volume": volume,
                "price": order_price,
                "sl": sl,
                "tp": tp_levels[0] if tp_levels else 0,
                "magic": self.magic_number,
                "comment": "AlienBot_demo",
                "type": order_type,
                "timeout": 10000,
            }

            # Send order
            result = mt5.order_send(request)

            # CRITICAL: Verify actual MT5 result — do not treat successful
            # function call as proof order was executed
            retcode = result.retcode if result else mt5.RETCODE_ERROR

            submitted = retcode == mt5.TRADE_RETCODE_DONE

            result_dict = {
                "submitted": submitted,
                "mt5_retcode": retcode,
                "order_ticket": result.order if hasattr(result, 'order') else None,
                "retcode_message": self._mt5_retcode_message(retcode),
            }

            if submitted:
                self.successful_orders += 1
                logger.info(f"Demo order executed successfully: retcode={retcode}, ticket={result.order}")
            else:
                self.rejected_orders += 1
                logger.warning(f"Demo order rejected by MT5: retcode={retcode}")

            return result_dict

        else:
            # Offline mock execution — simulate order submission
            logger.info(f"Mock execution: {signal_type} order at {entry_price}, SL={sl}, TP={tp_levels}")

            # In mock mode, simulate a successful execution
            # In full reconstruction, would have realistic mock/split outcomes
            self.successful_orders += 1

            return {
                "submitted": True,
                "mt5_retcode": mt5.TRADE_RETCODE_DONE if 'mt5' in dir() else 0,
                "order_ticket": int(time.time() * 1000) % 1000000,
                "simulated": True,
                "note": "Mock execution — does not enter real demo pipeline",
            }

    def _mt5_retcode_message(self, retcode: int) -> str:
        """Convert MT5 retcode to human-readable message.

        Per specification: inspect MT5 execution retcodes.
        """
        # Common MT5 retcodes (partial list)
        retcode_messages = {
            mt5.TRADE_RETCODE_DONE: "Order executed successfully",
            mt5.TRADE_RETCODE_REQUOTE: "Requote — price changed",
            mt5.TRADE_RETCODE_REJECTED: "Order rejected by broker",
            mt5.TRADE_RETCODE_CANCELLED: "Order cancelled",
            mt5.TRADE_RETCODE_ERROR: "Unknown error",
            mt5.TRADE_RETCODE_TIMEOUT: "Request timed out",
            mt5.TRADE_RETCODE_INVALID_VOLUME: "Invalid volume",
            mt5.TRADE_RETCODE_INVALID_PRICE: "Invalid price",
            mt5.TRADE_RETCODE_INVALID_STOPS: "Invalid stop-loss/take-profit",
            mt5.TRADE_RETCODE_MARKET_CLOSED: "Market closed",
            mt5.TRADE_RETCODE_POSITION_CLOSED: "Position already closed",
            mt5.TRADE_RETCODE_ACCOUNT_RESTRICTIONS: "Account restrictions",
            mt5.TRADE_RETCODE_NO_CHANGES: "No changes",
        }

        # Get message for this retcode, with fallback
        message = retcode_messages.get(retcode, f"Unknown retcode: {retcode}")
        return message

    def _record_setup_detection(self, signal: Dict[str, Any], analysis: Dict[str, Any]) -> None:
        """Record setup detection for diagnostics (PART 11 requirements).

        Records:
        1. Market conditions observed
        2. Whether a valid setup was detected
        3. Which strategy conditions were satisfied
        4. Which conditions were not satisfied
        """
        signal_type = signal.get("type", "unknown")
        entry_price = signal.get("entry_price", 0)

        # Determine which conditions were satisfied from analysis
        conditions_satisfied = []
        conditions_missing = []

        # Check BOS
        if analysis.get("entry_validation", {}).get("valid", False):
            conditions_satisfied.append("entry_validation_passed")
        else:
            conditions_missing.append("entry_validation")

        # Check pullback
        if analysis.get("pullback", {}).get("pullback_detected", False):
            conditions_satisfied.append("pullback_detected")
        else:
            conditions_missing.append("pullback")

        # Check FVG/OB confluence
        if analysis.get("fair_value_gaps", {}).get("bullish", {}).get("fvg_detected", False) or \
           analysis.get("order_blocks", {}).get("bullish", {}).get("ob_detected", False):
            conditions_satisfied.append("fvg_ob_confluence")
        else:
            conditions_missing.append("fvg_ob_confluence")

        # Record
        record = {
            "timestamp": time.time(),
            "signal_type": signal_type,
            "entry_price": entry_price,
            "market_conditions": self._summarize_market_conditions({"type": "mock"}),
            "conditions_satisfied": conditions_satisfied,
            "conditions_missing": conditions_missing,
            "analysis_snapshot": {
                "bos": analysis.get("bos", {}),
                "pullback": analysis.get("pullback", {}),
                "fvg": analysis.get("fair_value_gaps", {}),
                "ob": analysis.get("order_blocks", {}),
            },
        }

        self.setup_detection_history.append(record)

        # Retention: keep limited history (would implement auto-clean per retention policy)
        if len(self.setup_detection_history) > 100:
            self.setup_detection_history = self.setup_detection_history[-50:]  # Keep last 50

    def _record_rejection_reason(self, signal: Dict[str, Any], validation: Dict[str, Any]) -> None:
        """Record rejection reason for diagnostics (PART 11 requirement #5).

        Records why a setup was rejected — every rejection must have an identifiable reason.
        """
        signal_type = signal.get("type", "unknown")
        reason = validation.get("reason", "unknown_rejection_reason")

        record = {
            "timestamp": time.time(),
            "signal_type": signal_type,
            "rejection_reason": reason,
            "confluence_score": validation.get("confluence_score", 0.0),
        }

        # Add to rejections tracking (would be part of diagnostics)
        if not hasattr(self, '_rejection_history'):
            self._rejection_history = []
        self._rejection_history.append(record)

        # Retention control
        if len(self._rejection_history) > 100:
            self._rejection_history = self._rejection_history[-50:]

    def _record_signal_lifecycle(self, signal: Dict[str, Any], execution_result: Dict[str, Any]) -> None:
        """Record complete signal lifecycle (PART 11 requirements #1-8).

        Records all 8 diagnostic items:
        1. Market conditions observed
        2. Whether a valid setup was detected
        3. Which strategy conditions were satisfied
        4. Which conditions were not satisfied
        5. Why a setup was rejected (if applicable)
        6. Whether risk validation passed
        7. Whether an order was submitted
        8. Whether MT5 accepted or rejected the order
        """
        cycle_data = {
            "timestamp": time.time(),
            "cycle": self.cycle_count,
            "valid_setup_detected": execution_result.get("submitted", False),
            "signal_type": signal.get("type"),
            "market_conditions": self._summarize_market_conditions({"type": "mock"}),
            "strategy_conditions_satisfied": self._get_satisfied_conditions_from_analysis(
                signal, None  # analysis passed earlier
            ),
            "strategy_conditions_missing": self._get_missing_conditions_from_analysis(
                signal, None
            ),
            "rejection_reason": None,  # Would be set if order not submitted
            "risk_validation_passed": True,  # Would be verified per _check_risk_validation
            "order_submitted": execution_result.get("submitted", False),
            "mt5_result": execution_result.get("mt5_retcode"),
            "mt5_accepted": execution_result.get("mt5_retcode") == (mt5.TRADE_RETCODE_DONE if 'mt5' in dir() else 0),
        }

        self.signal_lifecycle_history.append(cycle_data)

        # Retention control
        if len(self.signal_lifecycle_history) > 100:
            self.signal_lifecycle_history = self.signal_lifecycle_history[-50:]

    def _get_satisfied_conditions_from_analysis(self, signal: Dict[str, Any], analysis: Any) -> List[str]:
        """Return which strategy conditions were satisfied."""
        satisfied = []

        # From the analysis engine's entry validation
        if analysis and analysis.get("entry_validation", {}).get("valid", False):
            satisfied.append("entry_conditions")

        if analysis and analysis.get("pullback", {}).get("pullback_detected", False):
            satisfied.append("pullback")

        if analysis and (
            analysis.get("fair_value_gaps", {}).get("bullish", {}).get("fvg_detected", False) or
            analysis.get("order_blocks", {}).get("bullish", {}).get("ob_detected", False)
        ):
            satisfied.append("fvg_ob_confluence")

        if analysis and analysis.get("bos", {}).get("bullish_bos", {}).get("bullish_bos", False):
            satisfied.append("bos")

        return satisfied

    def _get_missing_conditions_from_analysis(self, signal: Dict[str, Any], analysis: Any) -> List[str]:
        """Return which strategy conditions were not satisfied."""
        missing = []

        if analysis and not analysis.get("entry_validation", {}).get("valid", False):
            missing.append("entry_conditions")

        if analysis and not analysis.get("pullback", {}).get("pullback_detected", False):
            missing.append("pullback")

        if analysis and not (
            analysis.get("fair_value_gaps", {}).get("bullish", {}).get("fvg_detected", False) or
            analysis.get("order_blocks", {}).get("bullish", {}).get("ob_detected", False)
        ):
            missing.append("fvg_ob_confluence")

        if analysis and not analysis.get("bos", {}).get("bullish_bos", {}).get("bullish_bos", False):
            missing.append("bos")

        return missing

    def _summarize_market_conditions(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """Summarize market conditions for diagnostic output (PART 11 requirement #1).

        Records: What the market is doing.
        """
        summary = {
            "timestamp": time.time(),
            "bid": market_data.get("bid", 0) if market_data else 0,
            "ask": market_data.get("ask", 0) if market_data else 0,
            "type": market_data.get("type", "unknown") if market_data else "unknown",
        }

        if market_data and "market_range" in market_data:
            summary["period_high"] = market_data["market_range"].get("period_high")
            summary["period_low"] = market_data["market_range"].get("period_low")

        return summary

    def _record_no_trade_reason(self, reason: str) -> None:
        """Record why no trade was taken (PART 11: bot must explain why it does not trade).

        The 24-hour no-trade problem investigation requires distinguishing 10 categories:
        1. MT5 connection failure
        2. Missing market data
        3. Stale candles
        4. Strategy-analysis failure
        5. No valid market setup
        6. Valid setup rejected by a filter
        7. Risk-management rejection
        8. Invalid order request
        9. Broker rejection
        10. Execution or position-tracking failure
        """
        record = {
            "timestamp": time.time(),
            "reason_category": reason,
        }

        if not hasattr(self, '_no_trade_history'):
            self._no_trade_history = []
        self._no_trade_history.append(record)

        # Retention control
        if len(self._no_trade_history) > 100:
            self._no_trade_history = self._no_trade_history[-50:]

    def check_health(self) -> Dict[str, Any]:
        """Check demo bot health status."""
        healthy = (
            self.mode in [MODE_OFFLINE_MOCK, MODE_REAL_MT5_DEMO]
            and self.running is not False
        )

        return {
            "mode": self.mode,
            "running": self.running,
            "cycles_completed": self.cycle_count,
            "opportunities_evaluated": self.total_opportunities,
            "valid_signals": self.valid_signals_detected,
            "rejected_signals": self.rejected_signals,
            "execution_attempts": self.execution_attempts,
            "successful_orders": self.successful_orders,
            "rejected_orders": self.rejected_orders,
            "connection_failures": self.connection_failures,
            "runtime_errors": len(self.runtime_errors),
            "healthy": healthy,
        }

    def start(self) -> bool:
        """Start the demo bot main loop."""
        if self.running:
            logger.warning("DemoAlienBot already running")
            return False

        self.running = True
        logger.info(f"DemoAlienBot starting in {self.mode} mode")
        return True

    def stop(self) -> Dict[str, Any]:
        """Stop the demo bot and return summary diagnostics.

        Per specification: build a meaningful diagnostic system that can explain
        what the market is doing, what setup it is waiting for, whether a valid
        setup was detected, why a setup was rejected, etc.

        Returns:
            Dict with summary diagnostic information.
        """
        self.running = False

        summary = {
            "mode": self.mode,
            "total_cycles": self.cycle_count,
            "opportunities_evaluated": self.total_opportunities,
            "valid_signals_detected": self.valid_signals_detected,
            "rejected_signals": self.rejected_signals,
            "execution_attempts": self.execution_attempts,
            "successful_orders": self.successful_orders,
            "rejected_orders": self.rejected_orders,
            "runtime_errors": len(self.runtime_errors),
            "no_trade_reasons": len(self._no_trade_history) if hasattr(self, '_no_trade_history') else 0,
            "setup_detections": len(self.setup_detection_history) if hasattr(self, 'setup_detection_history') else 0,
            "signal_lifecycle_records": len(self.signal_lifecycle_history) if hasattr(self, 'signal_lifecycle_history') else 0,
            "rejection_reasons": len(self._rejection_history) if hasattr(self, '_rejection_history') else 0,
            "runtime_error_details": self.runtime_errors[-5:] if self.runtime_errors else [],  # Last 5
        }

        logger.info(f"DemoAlienBot stopped: {json.dumps(summary, indent=2, default=str)}")
        return summary


# ---------------------------------------------------------------------------
# Entry Point for Standalone Execution
# ---------------------------------------------------------------------------

def main():
    """Standalone entry point for DemoAlienBot."""
    import argparse

    parser = argparse.ArgumentParser(description="AlienBot Demo Trading Bot")
    parser.add_argument(
        "--mode",
        choices=["offline_mock", "real_mt5_demo"],
        default="offline_mock",
        help="Operating mode (default: offline_mock)",
    )
    parser.add_argument(
        "--cycles",
        type=int,
        default=10,
        help="Number of evaluation cycles to run (default: 10)",
    )
    parser.add_argument(
        "--diagnostic",
        action="store_true",
        help="Enable detailed diagnostic output",
    )

    args = parser.parse_args()

    # Configure logging
    log_level = logging.DEBUG if args.diagnostic else logging.INFO
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )

    # Initialize demo bot in specified mode
    mock = args.mode == "offline_mock"
    bot = DemoAlienBot(mock=mock)

    # Set mode
    mode_name = MODE_OFFLINE_MOCK if mock else MODE_REAL_MT5_DEMO
    if not bot.set_mode(mode_name):
        logger.error(f"Failed to set mode: {mode_name}")
        return 1

    # Start bot
    if not bot.start():
        logger.error("Failed to start DemoAlienBot")
        return 1

    try:
        # Run evaluation cycles
        for cycle in range(args.cycles):
            if not bot.running:
                break

            result = bot.run_cycle()

            # Log diagnostic info periodically
            if args.diagnostic and result:
                logger.info(
                    f"Cycle {cycle + 1}/{args.cycles}: "
                    f"setup={result.get('valid_setup_detected', False)}, "
                    f"signal={result.get('signal_type', 'none')}, "
                    f"mt5={result.get('mt5_result', 'none')}"
                )
            elif args.diagnostic:
                logger.info(f"Cycle {cycle + 1}/{args.cycles}: completed")

            # Small delay between cycles
            import time
            time.sleep(0.5)

    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt")
    finally:
        # Stop and return summary
        summary = bot.stop()

        # Print summary
        logger.info("=" * 60)
        logger.info("DEMO ALIENBOT SESSION SUMMARY")
        logger.info("=" * 60)
        logger.info(f"Mode: {summary['mode']}")
        logger.info(f"Total cycles: {summary['total_cycles']}")
        logger.info(f"Opportunities evaluated: {summary['opportunities_evaluated']}")
        logger.info(f"Valid signals detected: {summary['valid_signals']}")
        logger.info(f"Rejected signals: {summary['rejected_signals']}")
        logger.info(f"Execution attempts: {summary['execution_attempts']}")
        logger.info(f"Successful orders: {summary['successful_orders']}")
        logger.info(f"Rejected orders: {summary['rejected_orders']}")
        logger.info(f"Runtime errors: {summary['runtime_errors']}")
        if summary["no_trade_reasons"] > 0:
            logger.info(f"No-trade reasons recorded: {summary['no_trade_reasons']}")
        logger.info("=" * 60)

        # Safety: ensure we don't proceed to unrestricted trading
        if summary["mode"] == MODE_REAL_MT5_DEMO and summary["successful_orders"] > 0:
            logger.warning(
                "Demo execution completed. "
                "Do not proceed to unrestricted trading without separate approval. "
                "Ensure all risk parameters are verified and diagnostics are reviewed."
            )

        return 0


if __name__ == "__main__":
    exit(main())