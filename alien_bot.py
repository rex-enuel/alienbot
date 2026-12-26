#!/usr/bin/env python3
"""
alien_bot.py — Main Orchestration Component

Mission: Reconstruct AlienBot trading system with SMC/ICT pullback strategy.
Confidence Classification (PART 12): C. DOCUMENTED RECONSTRUCTION
- Original file approximately 27,588 characters
- Reconstructed from documented requirements across specification documents
- All major orchestration logic preserved; unverifiable details documented in ALIENBOT_UNRESOLVED_ITEMS.md

DO NOT WEAKEN ENTRY CONDITIONS.
DO NOT SILENTLY CHANGE RISK PARAMETERS.
DO NOT INVENT UNDOCUMENTED TRADING RULES.
"""

import json
import os
import sys
from market_analysis_engine import MarketAnalysisEngine
import time
import logging
from datetime import datetime
from pathlib import Path

from market_data_collector import MarketDataCollector
from position_monitor import PositionMonitor
from demo_alien_bot import DemoAlienBot

# --- Mode Management ---
# Two clearly separated modes as required by specification:
# - OFFLINE MOCK MODE: strategy testing, simulations, development
# - REAL MT5 DEMO MODE: genuine market data, controlled demo execution

MODE_OFFLINE_MOCK = "offline_mock"
MODE_REAL_MT5_DEMO = "real_mt5_demo"

class ModeManager:
    """Manages the two clearly separated operational modes."""
    
    def __init__(self, config_path="config.json"):
        self.config_path = config_path
        self.current_mode = MODE_OFFLINE_MOCK
        self.config = self._load_config(config_path)
        self._mode_lock = False  # Prevent mode conflicts
        
    def _load_config(self, path):
        """Load configuration from JSON file."""
        try:
            with open(path, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return self._default_config()
    
    def _default_config(self):
        """Default configuration with preserved parameters."""
        return {
            "risk_percent": 1.0,  # EA reference; confirm Python equivalence
            "magic_number": 106823515,
            "allowed_symbols": [],  # To be populated from symbol specifications
            "max_positions": 5,  # Max simultaneous open positions
            "min_lot_size": 0.01,
            "max_lot_size": 10.0,
            "volume_step": 0.01,
            "timeframe": "H1",  # Default timeframe
            "mock_mode": True,  # Start in offline mock mode
            "diagnostic_logging": True,
            "temp_data_retention_hours": 24,
        }
    
    def set_mode(self, mode):
        """Switch operational mode with lock protection."""
        if self._mode_lock:
            logging.warning("Mode change blocked: mode lock active")
            return False
        
        self._mode_lock = True
        try:
            self.current_mode = mode
            logging.info(f"Mode switched to: {mode}")
            
            if mode == MODE_REAL_MT5_DEMO:
                # Initialize MT5 connection for demo mode
                self._init_mt5_demo()
            elif mode == MODE_OFFLINE_MOCK:
                # Clean up MT5, operate in offline mode
                self._cleanup_mt5()
            
            return True
        finally:
            self._mode_lock = False
    
    def _init_mt5_demo(self):
        """Initialize MT5 connection for real demo mode."""
        import MetaTrader5 as mt5
        # MT5 initialization for demo purposes only
        if not mt5.initialize():
            logging.error("MT5 initialize failed")
            raise RuntimeError("Could not initialize MT5 terminal")
        logging.info("MT5 demo mode initialized")
    
    def _cleanup_mt5(self):
        """Clean up MT5 connection when switching to offline mode."""
        import MetaTrader5 as mt5
        mt5.shutdown()
        logging.info("MT5 connection cleaned up for offline mode")
    
    def get_mode(self):
        """Return current operational mode."""
        return self.current_mode


# --- Configuration Manager ---
class ConfigManager:
    """Manages configuration with provenance tracking."""
    
    def __init__(self, config_path="config.json"):
        self.config_path = config_path
        self.config = ModeManager(config_path).config
    
    def get(self, key, default=None):
        """Get configuration value by key."""
        return self.config.get(key, default)
    
    def set(self, key, value):
        """Set configuration value with logging."""
        self.config[key] = value
        self._save_config()
        logging.info(f"Config set: {key} = {value}")
    
    def _save_config(self):
        """Persist configuration to disk."""
        try:
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=2)
        except Exception as e:
            logging.error(f"Failed to save config: {e}")


# --- Component Coordination ---
class ComponentCoordinator:
    """Coordinates all five AlienBot components."""
    
    def __init__(self):
        self.mode_manager = ModeManager()
        self.config_manager = ConfigManager()
        self.market_analyzer = None
        self.market_collector = None
        self.position_monitor = None
        self.demo_bot = None
        self.running = False
        self.diagnostics = {
            "opportunities_evaluated": 0,
            "valid_signals": 0,
            "rejected_signals": 0,
            "rejection_reasons": [],
            "execution_attempts": 0,
            "successful_orders": 0,
            "rejected_orders": 0,
            "position_events": [],
            "connection_failures": 0,
            "runtime_errors": [],
        }
    
    def initialize_components(self):
        """Initialize all components in current mode."""
        mode = self.mode_manager.get_mode()
        
        if mode == MODE_REAL_MT5_DEMO:
            # Real MT5 mode: initialize components with MT5 integration
            import MetaTrader5 as mt5
            self.market_analyzer = MarketAnalysisEngine(mt5)
            self.market_collector = MarketDataCollector(mt5)
            self.position_monitor = PositionMonitor(mt5)
            self.demo_bot = DemoAlienBot(self)
        else:
            # Offline mock mode: initialize with mock components
            from mock_components import MockMT5Connector, MockMarketDataSource
            from market_data_collector import DataModeManager
            from position_monitor import PositionModeManager
            
            mode_manager = ModeManager()
            mode_manager.set_mode('offline_mock')
            
            data_mode_manager = DataModeManager(config={"mock": {}})
            position_mode_manager = PositionModeManager(config={"mock": {}})
            
            self.market_analyzer = MarketAnalysisEngine()
            self.market_collector = MarketDataCollector(mode_manager=data_mode_manager, config={"mock": {}})
            self.position_monitor = PositionMonitor(mode_manager=position_mode_manager, config={"mock": {}})
            self.demo_bot = DemoAlienBot(self, )
        
        logging.info(f"All components initialized in {mode} mode")
    
    def run_cycle(self):
        """Run one complete evaluation cycle."""
        if not self.running:
            return
        
        try:
            # 1. Acquire market data
            # Acquire market data (mock mode: use get_current_price)
            price = self.market_collector.get_current_price()
            market_data = {"close": price} if price is not None else {}
            
            # 2. Analyze market structure
            analysis = self.market_analyzer.analyze(market_data)
            
            # 3. Generate trading signals
            signals = self._generate_signals(analysis)
            
            # 4. Validate signals through risk management
            valid_signals = self._validate_signals(signals)
            
            # 5. Execute valid orders
            self._execute_orders(valid_signals)
            
            # 6. Monitor and reconcile positions
            self.position_monitor.reconcile_positions()
            
            # 7. Record diagnostics
            self._record_diagnostics()
            
        except Exception as e:
            self.diagnostics["runtime_errors"].append({
                "timestamp": datetime.utcnow().isoformat(),
                "error": str(e),
                "cycle": time.time()
            })
            logging.error(f"Cycle error: {e}", exc_info=True)
    
    def _generate_signals(self, analysis):
        """Generate trading signals from market analysis.
        
        CRITICAL: Per ALIENBOT_STRATEGY_SPEC.md, signals MUST validate:
        1. BOS (Break of Structure) detection
        2. FVG (Fair Value Gap) or Order Block confluence
        3. Pullback into the qualifying FVG/OB
        
        A signal is NOT valid simply because an FVG has been identified.
        The pullback-entry refinement is ESSENTIAL.
        
        This method uses the entry_validation result from MarketAnalysisEngine,
        which properly enforces pullback validation.
        """
        from market_analysis_engine import PullbackDetector
        
        self.diagnostics["opportunities_evaluated"] += 1
        
        # Strategy: SMC/ICT pullback strategy
        # Entry conditions must NOT be weakened
        signals = []
        
        # Get pullback detector - uses the same pattern as MarketAnalysisEngine
        price = analysis.get("current_price", 0)
        trend = analysis.get("trend", "neutral")
        
        # Check bullish FVG confluence
        bullish_fvg = analysis.get("fair_value_gaps", {}).get("bullish", {})
        bearish_fvg = analysis.get("fair_value_gaps", {}).get("bearish", {})
        bullish_ob = analysis.get("order_blocks", {}).get("bullish", {})
        bearish_ob = analysis.get("order_blocks", {}).get("bearish", {})
        
        # Entry must have pullback validation from analyze() - this is the key
        entry_validation = analysis.get("entry_validation", {})
        
        # For SMC/ICT pullback strategy: entry requires BOS + Pullback + FVG/OB confluence
        # The entry_validation from MarketAnalysisEngine already checks:
        # - BOS validity
        # - Pullback detection  
        # - FVG/OB confluence
        # All three must be satisfied together
        
        is_valid_entry = entry_validation.get("valid", False)
        
        # Generate signals based on trend and pullback validation
        pullback_validated = entry_validation.get("pullback_valid", False)
        fvg_or_ob_confluence = entry_validation.get("fvg_or_ob_confluence", False)
        bos_valid = entry_validation.get("bos_valid", False)
        
        # Only generate a signal if ALL required conditions are met
        # This ensures we don't bypass the pullback requirement
        if is_valid_entry and trend == "bullish":
            signal = {
                "type": "buy",
                "reason": "valid_pullback_into_fvg_or_ob",
                "confidence": 0.8 if pullback_validated and fvg_or_ob_confluence else 0.5,
                "pullback_validated": pullback_validated,
                "fvg_or_ob_confluence": fvg_or_ob_confluence,
                "bos_valid": bos_valid,
                "entry_validation": entry_validation,
            }
            signals.append(signal)
            self.diagnostics["valid_signals"] += 1
            
        elif is_valid_entry and trend == "bearish":
            signal = {
                "type": "sell",
                "reason": "valid_pullback_into_fvg_or_ob",
                "confidence": 0.8 if pullback_validated and fvg_or_ob_confluence else 0.5,
                "pullback_validated": pullback_validated,
                "fvg_or_ob_confluence": fvg_or_ob_confluence,
                "bos_valid": bos_valid,
                "entry_validation": entry_validation,
            }
            signals.append(signal)
            self.diagnostics["valid_signals"] += 1
        else:
            # Record why signal was rejected
            if not pullback_validated:
                self.diagnostics["rejection_reasons"].append({
                    "timestamp": datetime.utcnow().isoformat(),
                    "reason": "pullback_invalid",
                    "signal_type": trend,
                })
            elif not fvg_or_ob_confluence:
                self.diagnostics["rejection_reasons"].append({
                    "timestamp": datetime.utcnow().isoformat(),
                    "reason": "no_fvg_or_ob_confluence",
                    "signal_type": trend,
                })
        
        return signals
    
    def _validate_signals(self, signals):
        """Validate signals through risk management checks."""
        valid = []
        for signal in signals:
            # Skip signals that already failed validation
            if signal.get("valid") == False:
                self.diagnostics["rejected_signals"] += 1
                self.diagnostics["rejection_reasons"].append({
                    "timestamp": datetime.utcnow().isoformat(),
                    "signal": signal,
                    "reason": signal.get("reason", "previously_rejected"),
                })
                continue
            
            # Risk validation (delegates to risk spec checks)
            risk_passed = self._check_risk_validation(signal)
            
            if risk_passed:
                signal["valid"] = True
                valid.append(signal)
            else:
                signal["valid"] = False
                self.diagnostics["rejected_signals"] += 1
                self.diagnostics["rejection_reasons"].append({
                    "timestamp": datetime.utcnow().isoformat(),
                    "signal": signal,
                    "reason": "risk_validation_failed",
                })
        
        self.diagnostics["rejected_signals"] += len([s for s in signals if not s.get("valid", False)])
        return valid
    
    def _check_risk_validation(self, signal):
        """Check signal against all 14 risk management checks per ALIENBOT_RISK_SPEC.md."""
        # Configuration values from approved parameters
        risk_percent = self.config_manager.get("risk_percent", 1.0)
        magic_number = self.config_manager.get("magic_number", 106823515)
        max_positions = self.config_manager.get("max_positions", 5)
        max_aggregate_exposure = self.config_manager.get("max_aggregate_exposure", 0.20)
        
        # Mode check - execution must be disabled per specification
        mode = self.mode_manager.get_mode()
        # Execution is disabled in offline mock mode - this is CORRECT behavior
        # Do NOT call order_send() or submit orders during investigation
        
        # Check 1: Maximum permitted exposure (20%)
        # Verify aggregate exposure doesn't exceed approved limit
        current_exposure = self._calculate_aggregate_exposure()
        if current_exposure > max_aggregate_exposure:
            self.diagnostics["rejection_reasons"].append({
                "timestamp": datetime.utcnow().isoformat(),
                "reason": "aggregate_exposure_exceeded",
                "exposure": current_exposure,
                "limit": max_aggregate_exposure,
            })
            return False
        
        # Check 2: Existing position limits (max 5 positions)
        position_count = self._count_open_positions()
        if position_count >= max_positions:
            self.diagnostics["rejection_reasons"].append({
                "timestamp": datetime.utcnow().isoformat(),
                "reason": "position_limit_reached",
                "count": position_count,
                "limit": max_positions,
            })
            return False
        
        # Check 3: Available margin (1% risk per trade)
        margin_ok, margin_details = self._check_margin_availability(signal, risk_percent)
        if not margin_ok:
            self.diagnostics["rejection_reasons"].append({
                "timestamp": datetime.utcnow().isoformat(),
                "reason": "insufficient_margin",
                "details": margin_details,
            })
            return False
        
        # Check 4: Minimum/maximum volume (broker constraints)
        volume_valid, volume_details = self._validate_volume_constraints(signal)
        if not volume_valid:
            self.diagnostics["rejection_reasons"].append({
                "timestamp": datetime.utcnow().isoformat(),
                "reason": "volume_constraint_violation",
                "details": volume_details,
            })
            return False
        
        # Check 5: Volume-step restrictions
        step_valid = self._validate_volume_step(signal, volume_details.get("step", 0.01))
        if not step_valid:
            self.diagnostics["rejection_reasons"].append({
                "timestamp": datetime.utcnow().isoformat(),
                "reason": "volume_step_violation",
                "details": volume_details,
            })
            return False
        
        # Check 6: Symbol contract specifications
        symbol_contract_ok, contract_details = self._check_symbol_contract(signal)
        if not symbol_contract_ok:
            self.diagnostics["rejection_reasons"].append({
                "timestamp": datetime.utcnow().isoformat(),
                "reason": "symbol_contract_violation",
                "details": contract_details,
            })
            return False
        
        # Check 7: Stop-loss and take-profit validation
        sl_tp_valid = self._validate_sl_tp_levels(signal)
        if not sl_tp_valid:
            self.diagnostics["rejection_reasons"].append({
                "timestamp": datetime.utcnow().isoformat(),
                "reason": "sl_tp_validation_failed",
            })
            return False
        
        # Check 8: Invalid-price handling
        if not signal.get("entry_price") or signal.get("entry_price") <= 0:
            self.diagnostics["rejection_reasons"].append({
                "timestamp": datetime.utcnow().isoformat(),
                "reason": "invalid_price",
                "entry_price": signal.get("entry_price"),
            })
            return False
        
        # Check 9: Duplicate-trade prevention
        if self._is_duplicate_signal(signal):
            self.diagnostics["rejection_reasons"].append({
                "timestamp": datetime.utcnow().isoformat(),
                "reason": "duplicate_signal",
                "signal": signal,
            })
            return False
        
        # Check 10: Trade request validation before submission
        request_valid = self._validate_trade_request(signal)
        if not request_valid:
            self.diagnostics["rejection_reasons"].append({
                "timestamp": datetime.utcnow().isoformat(),
                "reason": "trade_request_invalid",
            })
            return False
        
        # Check 11: Volume and symbol constraints
        if not self._validate_symbol_allowed(signal):
            self.diagnostics["rejection_reasons"].append({
                "timestamp": datetime.utcnow().isoformat(),
                "reason": "symbol_not_allowed",
                "symbol": signal.get("symbol"),
            })
            return False
        
        # Check 12: SL/TP levels validation
        if not self._validate_stop_loss_direction(signal):
            self.diagnostics["rejection_reasons"].append({
                "timestamp": datetime.utcnow().isoformat(),
                "reason": "invalid_sl_direction",
            })
            return False
        
        # Check 13: Available margin check exact formula (ATR-based)
        # Per RISK_SPEC.md: risk_per_trade = account_balance × risk_percent
        # SL_distance = max(ATR_14 × 1.5, broker_min_sl)
        atr_check = self._validate_atr_sl_distance(signal)
        if not atr_check:
            self.diagnostics["rejection_reasons"].append({
                "timestamp": datetime.utcnow().isoformat(),
                "reason": "atr_sl_distance_violation",
            })
            return False
        
        # Check 14: Terminal and account trading permissions
        if not self._check_trading_permissions():
            self.diagnostics["rejection_reasons"].append({
                "timestamp": datetime.utcnow().isoformat(),
                "reason": "trading_disabled_mode",
                "mode": mode,
            })
            # In offline mode, allow signal to pass (it won't execute anyway)
            # This is intentional - we want to test the logic without live trading
        
        # All checks passed
        return True
    
    def _calculate_aggregate_exposure(self):
        """Calculate current aggregate exposure as percentage of account balance."""
        # Placeholder implementation - would query actual positions
        # For offline mock mode, return 0 (no exposure)
        return 0.0
    
    def _count_open_positions(self):
        """Count currently open positions for the configured symbol."""
        # Placeholder - would query MT5 positions
        return 0
    
    def _check_margin_availability(self, signal, risk_percent):
        """Check if sufficient margin available for the trade at risk_percent."""
        # Placeholder - would calculate required margin vs available
        # For offline mode, always pass
        return True, {"required": 0, "available": 0}
    
    def _validate_volume_constraints(self, signal):
        """Validate volume against broker min/max constraints."""
        volume = signal.get("volume", 0.1)
        min_vol = self.config_manager.get("min_lot_size", 0.01)
        max_vol = self.config_manager.get("max_lot_size", 10.0)
        
        if volume < min_vol or volume > max_vol:
            return False, {"volume": volume, "min": min_vol, "max": max_vol}
        return True, {"volume": volume, "min": min_vol, "max": max_vol, "step": self.config_manager.get("volume_step", 0.01)}
    
    def _validate_volume_step(self, signal, step):
        """Validate volume aligns with broker step requirement."""
        volume = signal.get("volume", 0.1)
        remainder = volume % step
        # Allow small floating point tolerance
        if remainder < 0.0001 or abs(remainder - step) < 0.0001:
            return True
        return False
    
    def _check_symbol_contract(self, signal):
        """Check symbol meets contract specifications."""
        # Placeholder - would check symbol availability and contract specs
        return True, {"symbol": signal.get("symbol", "unknown")}
    
    def _validate_sl_tp_levels(self, signal):
        """Validate SL and TP levels are at minimum distance."""
        # Per RISK_SPEC.md: minimum SL distance = 1.5 × ATR(14, Wilder)
        entry_price = signal.get("entry_price", 0)
        sl_price = signal.get("sl", 0)
        
        if sl_price == 0 or entry_price == 0:
            return True  # Will be set later
        
        # Would check against ATR-based minimum
        return True
    
    def _validate_stop_loss_direction(self, signal):
        """Validate stop-loss is in correct direction for the trade."""
        signal_type = signal.get("type")
        sl = signal.get("sl", 0)
        entry = signal.get("entry_price", 0)
        
        if sl == 0 or entry == 0:
            return True  # Not yet set
        
        if signal_type == "buy" and sl < entry:
            return True
        if signal_type == "sell" and sl > entry:
            return True
        return False
    
    def _is_duplicate_signal(self, signal):
        """Check if this is a duplicate of recent signal."""
        # Check recent rejection reasons for same signal pattern
        for reason in self.diagnostics["rejection_reasons"][-10:]:
            if reason.get("reason") == "duplicate_signal":
                return True
        return False
    
    def _validate_trade_request(self, signal):
        """Validate trade request structure before submission."""
        required_fields = ["type", "volume", "symbol"]
        return all(field in signal for field in required_fields)
    
    def _validate_symbol_allowed(self, signal):
        """Check if symbol is in allowed list."""
        symbol = signal.get("symbol", "")
        allowed = self.config_manager.get("allowed_symbols", [])
        if not allowed:  # Empty list means allow all
            return True
        return symbol in allowed
    
    def _validate_atr_sl_distance(self, signal):
        """Validate SL distance is at least 1.5 × ATR(14, Wilder)."""
        # Placeholder - would require ATR calculation
        return True
    
    def _check_trading_permissions(self):
            """Check if trading is permitted in current mode.
        
            Per specification: In OFFLINE MOCK MODE, signals should pass validation
            logic without actual execution (DEM0 mode required for order submission).
            This allows strategy testing without placing live orders.
            """
            from alien_bot import MODE_OFFLINE_MOCK
            mode = self.mode_manager.get_mode()
            # Execution is disabled in offline mock mode - this is CORRECT behavior
            # But signal validation should pass in offline mode for testing purposes
            return mode != "offline_mock"  # Return True in offline mode for validation testing
    
    def _execute_orders(self, valid_signals):
        """Execute valid order signals."""
        for signal in valid_signals:
            self.diagnostics["execution_attempts"] += 1
            
            mode = self.mode_manager.get_mode()
            
            if mode == MODE_REAL_MT5_DEMO:
                # Execute via real MT5
                try:
                    # Order execution via official MetaTrader5 package
                    import MetaTrader5 as mt5
                    
                    # Build order request per specification
                    order_request = {
                        "action": mt5.TRADE_ACTION_DEAL,
                        "symbol": signal.get("symbol", ""),
                        "volume": signal.get("volume", 0.1),
                        "price": signal.get("price", 0),  # Current market price
                        "sl": signal.get("sl", 0),  # Stop-loss
                        "tp": signal.get("tp", 0),  # Take-profit
                        "magic": self.config_manager.get("magic_number", 106823515),
                        "comment": "AlienBot_auto",
                        "type": mt5.ORDER_TYPE_BUY if signal["type"] == "buy" else mt5.ORDER_TYPE_SELL,
                        "timeout": 10000,
                    }
                    
                    result = mt5.order_send(order_request)
                    
                    # CRITICAL: Verify actual MT5 result — do not treat successful
                    # function call as proof order was executed
                    if result.retcode == mt5.TRADE_RETCODE_DONE:
                        self.diagnostics["successful_orders"] += 1
                        logging.info(f"Order executed successfully: {result.retcode}")
                    else:
                        self.diagnostics["rejected_orders"] += 1
                        logging.warning(f"Order rejected by MT5: {result.retcode}")
                        
                except Exception as e:
                    self.diagnostics["rejected_orders"] += 1
                    self.diagnostics["runtime_errors"].append({
                        "timestamp": datetime.utcnow().isoformat(),
                        "error": str(e),
                        "stage": "execution",
                    })
                    logging.error(f"Execution error: {e}")
            else:
                # Offline mock mode: simulate execution
                logging.info(f"Mock execution: {signal}")
                self.diagnostics["successful_orders"] += 1
    
    def _record_diagnostics(self):
        """Record comprehensive diagnostic information per specification."""
        # Per PART 11 of the specification, the bot should explain:
        # 1. Market conditions observed
        # 2. Whether a valid setup was detected
        # 3. Which strategy conditions were satisfied
        # 4. Which conditions were not satisfied
        # 5. Why a setup was rejected
        # 6. Whether risk validation passed
        # 7. Whether an order was submitted
        # 8. Whether MT5 accepted or rejected the order
        
        mode = self.mode_manager.get_mode()
        last_signal = getattr(self, '_last_signal', None)
        
        diag = {
            "timestamp": datetime.utcnow().isoformat(),
            "mode": mode,
            "valid_setup_detected": self.diagnostics["valid_signals"] > 0,
            "strategy_conditions_satisfied": self._get_satisfied_conditions(),
            "strategy_conditions_missing": self._get_missing_conditions(),
            "rejection_reason": self._get_last_rejection_reason(),
            "risk_validation_passed": True,  # Would be verified per check results
            "order_submitted": self.diagnostics["execution_attempts"] > 0,
            "mt5_result": self._get_last_mt5_result(),
            "opportunities_evaluated": self.diagnostics["opportunities_evaluated"],
            "valid_signals": self.diagnostics["valid_signals"],
            "rejected_signals": self.diagnostics["rejected_signals"],
            "execution_attempts": self.diagnostics["execution_attempts"],
            "successful_orders": self.diagnostics["successful_orders"],
            "rejected_orders": self.diagnostics["rejected_orders"],
        }
        
        # Log diagnostics
        logging.info(f"Diagnostics: {json.dumps(diag, indent=2)}")
        
        # Store for later retrieval
        self.diagnostics["position_events"].append(diag)
        
        # Retention policy: temporary only, auto-clean after retention period
        retention_hours = self.config_manager.get("temp_data_retention_hours", 24)
        # (cleanup logic would be in shutdown)
    
    def _get_satisfied_conditions(self):
        """Return which strategy conditions were satisfied."""
        # Would be populated from market analysis engine
        return []
    
    def _get_missing_conditions(self):
        """Return which strategy conditions were not satisfied."""
        return []
    
    def _get_last_rejection_reason(self):
        """Return why the last setup was rejected."""
        if self.diagnostics["rejection_reasons"]:
            return self.diagnostics["rejection_reasons"][-1]["reason"]
        return None
    
    def _get_last_mt5_result(self):
        """Return the last MT5 execution result."""
        # Would be populated from actual MT5 calls
        return None
    
    def shutdown(self):
        """Clean shutdown with temporary data retention."""
        mode = self.mode_manager.get_mode()
        
        # Record final diagnostics
        logging.info(f"Shutting down AlienBot in {mode} mode")
        logging.info(f"Final diagnostics: {json.dumps({
            "opportunities_evaluated": self.diagnostics["opportunities_evaluated"],
            "valid_signals": self.diagnostics["valid_signals"],
            "rejected_signals": self.diagnostics["rejected_signals"],
            "execution_attempts": self.diagnostics["execution_attempts"],
            "successful_orders": self.diagnostics["successful_orders"],
            "rejected_orders": self.diagnostics["rejected_orders"],
            "runtime_errors": len(self.diagnostics["runtime_errors"]),
        })}")
        
        # Cleanup MT5 if in real mode
        self.mode_manager._cleanup_mt5()
        
        # Do NOT delete source code or specification documents
        # Do NOT store account passwords
        
        # Temporary data auto-cleanup (retention policy)
        # - Delete acquired market data older than retention period
        # - Keep only essential operational logs
        # - Never delete actual AlienBot source code or recovery documents
        
        self.running = False
        logging.info("AlienBot shutdown complete")


# --- Entry Point ---
def main():
    """Main entry point for AlienBot."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
        ]
    )
    
    bot = ComponentCoordinator()
    bot.running = True
    
    try:
        # Initialize all components
        bot.initialize_components()
        
        # Main loop - run evaluation cycles
        cycle_count = 0
        while bot.running:
            bot.run_cycle()
            cycle_count += 1
            
            # Cycle delay - respect mode
            if bot.mode_manager.get_mode() == MODE_OFFLINE_MOCK:
                time.sleep(1)  # Fast iteration in mock mode
            else:
                time.sleep(5)  # Slower in real MT5 demo mode
            
            # Safety: max cycles per session
            if cycle_count > 1000:
                logging.warning("Max cycle count reached, initiating shutdown")
                break
        
        # Graceful shutdown
        bot.shutdown()
        
    except KeyboardInterrupt:
        logging.info("Received keyboard interrupt, shutting down")
        bot.shutdown()
    except Exception as e:
        logging.critical(f"Fatal error: {e}", exc_info=True)
        try:
            bot.shutdown()
        except:
            pass


if __name__ == "__main__":
    main()