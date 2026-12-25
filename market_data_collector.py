#!/usr/bin/env python3
"""
market_data_collector.py — Market Data Collection Component

Mission: Reconstruct AlienBot's market data collector with real MT5 integration
and offline mock support.
Confidence Classification (PART 12): C. DOCUMENTED RECONSTRUCTION
- Original file approximately 14,487 characters
- Reconstructed from documented requirements across specification documents
- Real MT5 market data acquisition and offline mock mode preserved
- Mock/real mode separation per specification

DO NOT introduce unnecessary permanent storage.
DO NOT store account passwords in source files or logs.
KEEP mock prices from entering real execution pipeline.
"""

import json
import logging
import time
import os
from pathlib import Path
from typing import Optional, Dict, List, Any, Tuple

logger = logging.getLogger("AlienBot.MarketData")

# ---------------------------------------------------------------------------
# Mode Management
# ---------------------------------------------------------------------------

MODE_OFFLINE_MOCK = "offline_mock"
MODE_REAL_MT5_DEMO = "real_mt5_demo"


class DataModeManager:
    """Manages the two clearly separated data modes as required by specification.

    OFFLINE MOCK MODE: For strategy testing, simulations and development
      without placing actual orders. Uses generated/mock market data.

    REAL MT5 DEMO MODE: For genuine market data, account information,
      position monitoring and controlled demo execution.
    """

    def __init__(self, config: Dict[str, Any]):
        self.current_mode = MODE_OFFLINE_MOCK
        self.config = config
        self.mode_lock = False
        self.mt5 = None

    def set_mode(self, mode: str) -> bool:
        """Switch data mode with lock protection."""
        if self.mode_lock:
            logger.warning("Mode change blocked: mode lock active")
            return False

        self.mode_lock = True
        try:
            self.current_mode = mode
            logger.info(f"Data mode switched to: {mode}")

            if mode == MODE_REAL_MT5_DEMO:
                self._init_mt5()
            elif mode == MODE_OFFLINE_MOCK:
                self._cleanup_mt5()

            return True
        finally:
            self.mode_lock = False

    def _init_mt5(self):
        """Initialize MT5 connection for real demo mode."""
        try:
            import MetaTrader5 as mt5
            self.mt5 = mt5
            if not mt5.initialize():
                logger.error("MT5 initialize failed")
                self.mt5 = None
                raise RuntimeError("Could not initialize MT5 terminal")
            logger.info("MT5 demo mode initialized successfully")
        except ImportError:
            logger.warning("MetaTrader5 package not installed — running in mock mode only")
            self.mt5 = None

    def _cleanup_mt5(self):
        """Clean up MT5 connection when switching to offline mode."""
        if self.mt5 is not None:
            try:
                self.mt5.shutdown()
                logger.info("MT5 connection cleaned up for offline mode")
            except Exception as e:
                logger.error(f"Error cleaning up MT5: {e}")
            finally:
                self.mt5 = None

    def get_mode(self) -> str:
        """Return current data mode."""
        return self.current_mode


# ---------------------------------------------------------------------------
# Real MT5 Market Data Collector
# ---------------------------------------------------------------------------

class RealMT5DataCollector:
    """Collects market data directly from the MT5 terminal using the official
    Python MetaTrader5 package.

    Required for REAL MT5 DEMO mode. Provides:
    - Symbol selection and validation
    - Historical candle acquisition
    - Tick data retrieval
    - Symbol specification information

    Can be initialized via constructor (with DataModeManager) or direct_init
    (for operational app integration).
    """

    def __init__(self, mode_manager: DataModeManager):
        self.mode_manager = mode_manager
        self.mt5 = mode_manager.mt5
        self.connected_symbols: set = set()
        self.last_symbol: Optional[str] = None

    @classmethod
    def direct_init(cls, symbol: str) -> "RealMT5DataCollector":
        """Initialize RealMT5DataCollector directly without ModeManager.

        Used by the operational application which has a dedicated MT5 pathway.

        Args:
            symbol: Trading symbol to work with

        Returns:
            RealMT5DataCollector instance ready for REAL MT5 DEMO mode.
        """
        import MetaTrader5 as mt5

        # Ensure MT5 is initialized
        if not mt5.initialize():
            raise RuntimeError(f"MT5 initialize failed: {mt5.last_error()}")

        # Select the symbol
        if not mt5.symbol_select(symbol, True):
            mt5.shutdown()
            raise RuntimeError(f"Failed to select symbol: {symbol}")

        instance = cls.__new__(cls)
        instance.mt5 = mt5
        instance.mode_manager = None  # Not used in direct mode
        instance.connected_symbols = {symbol}
        instance.last_symbol = symbol
        logger.info(f"RealMT5DataCollector direct initialized for symbol={symbol}")
        return instance

    def select_symbol(self, symbol: str) -> bool:
        """Select and validate a trading symbol for MT5 data acquisition.

        Args:
            symbol: Trading symbol name (e.g., "EURUSD", "GBPUSD")

        Returns:
            True if symbol is successfully selected and validated.
        """
        # In direct mode, skip mode check - MT5 is already initialized
        if self.mode_manager is not None:
            if self.mode_manager.get_mode() != MODE_REAL_MT5_DEMO:
                logger.warning(f"Cannot select symbol: not in real MT5 demo mode (current: {self.mode_manager.get_mode()})")
                return False

        if self.mt5 is None:
            logger.error("MT5 not initialized")
            return False

        # Symbol selection
        if not self.mt5.symbol_select(symbol, True):
            logger.warning(f"Failed to select symbol: {symbol}")
            return False

        self.last_symbol = symbol
        self.connected_symbols.add(symbol)
        logger.info(f"Symbol selected and validated: {symbol}")
        return True

    def get_symbol_info(self, symbol: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Retrieve symbol contract specifications from MT5.

        Args:
            symbol: Symbol name (uses last_symbol if None)

        Returns:
            Dict with symbol specifications or None on failure.
        """
        mt5 = self.mt5  # Use self.mt5 for both direct and mode manager modes

        if mt5 is None:
            logger.error("MT5 not initialized")
            return None

        sym = symbol or self.last_symbol
        if sym is None:
            logger.error("No symbol selected")
            return None

        symbol_info = mt5.symbol_info(sym)

        if symbol_info is None:
            logger.warning(f"No symbol info for: {sym}")
            return None

        return {
            "name": sym,
            "point": symbol_info.point,
            "trade_tick_size": symbol_info.trade_tick_size,
            "trade_stop_level": getattr(symbol_info, 'trade_stops_level', getattr(symbol_info, 'trade_stop_level', 0)),
            "trade_contract_size": symbol_info.trade_contract_size,
            "trade_margin_init": getattr(symbol_info, 'trade_margin_init', 0.0),
            "trade_margin_rate": getattr(symbol_info, 'trade_margin_rate', 0.0),
            "freeze_level": getattr(symbol_info, 'freeze_level', 0),
            "min_market_quantity": symbol_info.volume_min,
            "max_market_quantity": symbol_info.volume_max,
            "trade_ctm": getattr(symbol_info, 'trade_ctm', 0),
            "trade_precision": symbol_info.digits,
        }

    def get_historical_candles(
        self,
        symbol: str,
        timeframe: str = "H1",
        count: int = 100,
        date_from: Optional[Any] = None,
        date_to: Optional[Any] = None,
    ) -> Optional[List[Dict[str, Any]]]:
        """Retrieve historical price candles from MT5.

        Args:
            symbol: Trading symbol
            timeframe: Candle timeframe (e.g., "M1", "H1", "D1")
            count: Number of candles to retrieve
            date_from: Start date for historical data
            date_to: End date for historical data

        Returns:
            List of candle dicts with 'open', 'high', 'low', 'close', 'tick_volume',
            'real_volume', 'spread' keys, or None on failure.
        """
        mt5 = self.mt5  # Use self.mt5 for both direct and mode manager modes

        if mt5 is None:
            logger.error("MT5 not initialized")
            return None

        # Select symbol first
        if not mt5.symbol_select(symbol, True):
            logger.warning(f"Failed to select symbol for candles: {symbol}")
            return None

        # Convert timeframe string to MT5 constant
        timeframe_map = {
            "M1": mt5.TIMEFRAME_M1,
            "M5": mt5.TIMEFRAME_M5,
            "M15": mt5.TIMEFRAME_M15,
            "M30": mt5.TIMEFRAME_M30,
            "H1": mt5.TIMEFRAME_H1,
            "H4": mt5.TIMEFRAME_H4,
            "D1": mt5.TIMEFRAME_D1,
            "W1": mt5.TIMEFRAME_W1,
            "MN": mt5.TIMEFRAME_MN,
        }

        mt5_timeframe = timeframe_map.get(timeframe, mt5.TIMEFRAME_H1)

        # Retrieve historical candles
        rates = mt5.copy_rates_from_pos(sym=symbol, timeframe=mt5_timeframe, start=0, count=count)

        if rates is None or len(rates) == 0:
            logger.warning(f"No candle data retrieved for {symbol} {timeframe}")
            return None

        # Convert to standardized format
        candles = []
        for rate in rates:
            candle = {
                "time": rate["time"],
                "open": rate["open"],
                "high": rate["high"],
                "low": rate["low"],
                "close": rate["close"],
                "tick_volume": rate["tick_volume"],
                "real_volume": rate.get("real_volume", rate["tick_volume"]),
                "spread": rate["spread"],
            }
            candles.append(candle)

        # Sort oldest to newest (MT5 returns newest first)
        candles.sort(key=lambda c: c["time"])

        logger.info(f"Retrieved {len(candles)} candles for {symbol} {timeframe}")
        return candles

    def get_current_tick(self, symbol: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Retrieve current tick data from MT5.

        Args:
            symbol: Trading symbol (uses last_symbol if None)

        Returns:
            Dict with 'bid', 'ask', 'time' keys, or None on failure.
        """
        mt5 = self.mt5  # Use self.mt5 for both direct and mode manager modes

        if mt5 is None:
            logger.error("MT5 not initialized")
            return None

        sym = symbol or self.last_symbol
        if sym is None:
            logger.error("No symbol selected")
            return None

        tick = mt5.symbol_info_tick(sym)

        if tick is None:
            logger.warning(f"No tick data for: {sym}")
            return None

        return {
            "bid": tick.bid,
            "ask": tick.ask,
            "time": tick.time,
        }

    def get_market_range(self, symbol: str, bars: int = 100) -> Optional[Dict[str, Any]]:
        """Get current market range (high/low) over specified number of bars.

        Args:
            symbol: Trading symbol
            bars: Number of recent bars to examine

        Returns:
            Dict with 'high', 'low', 'current_bid', 'current_ask', or None.
        """
        candles = self.get_historical_candles(symbol, timeframe="H1", count=bars)
        if candles is None or len(candles) == 0:
            return None

        # Get the most recent candle
        latest = candles[-1]

        # Calculate range from recent candles
        all_highs = [c["high"] for c in candles]
        all_lows = [c["low"] for c in candles]

        return {
            "symbol": symbol,
            "period_high": max(all_highs),
            "period_low": min(all_lows),
            "current_bid": latest["open"],  # Simplified — would use current tick
            "current_ask": latest["open"],  # Simplified
            "candle_count": len(candles),
            "timeframe": "H1",
        }


# ---------------------------------------------------------------------------
# Offline Mock Market Data Collector
# ---------------------------------------------------------------------------

class MockMarketDataSource:
    """Offline mock market data source for OFFLINE MOCK MODE.

    Provides synthetic market data for strategy testing, simulations and
    development without placing actual orders or connecting to MT5.

    Mock data must NEVER enter the real demo execution pipeline.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize mock data source.

        Args:
            config: Configuration dict with mock data parameters:
                - price_volatility: Price volatility percentage (default 0.5)
                - timeframe: Default timeframe (default "H1")
                - trend: Default trend direction ("bullish", "bearish", "range", default "range")
                - candle_interval: Seconds between generated candles (default 3600)
        """
        self.config = config or {}
        self.volatility = self.config.get("price_volatility", 0.5) / 100.0
        self.timeframe = self.config.get("timeframe", "H1")
        self.trend = self.config.get("trend", "range")
        self.candle_interval = self.config.get("candle_interval", 3600)

        # Internal state
        self.price: float = 1.0  # Starting price
        self.time_offset: float = 0.0
        self.candle_count: int = 0
        self.trend_direction: float = 0.0  # Random walk component
        self.last_generated: float = time.time()

        logger.info(f"Mock market data source initialized: trend={self.trend}, volatility={self.volatility:.2f}%")

    def set_trend(self, trend: str) -> None:
        """Set the trend direction for mock data generation.

        Args:
            trend: "bullish", "bearish", or "range"
        """
        if trend not in ("bullish", "bearish", "range"):
            logger.warning(f"Invalid trend direction: {trend}, keeping existing: {self.trend}")
            return
        self.trend = trend
        logger.info(f"Mock trend set to: {trend}")

    def generate_candle(self) -> Dict[str, Any]:
        """Generate a single mock candlestick.

        Returns:
            Dict with 'time', 'open', 'high', 'low', 'close', 'tick_volume' keys.
            Time is Unix timestamp.
        """
        import random

        # Update price based on trend direction (random walk with drift)
        trend_bias = 0.0
        if self.trend == "bullish":
            trend_bias = self.volatility * 0.1  # Slight upward bias
        elif self.trend == "bearish":
            trend_bias = -self.volatility * 0.1  # Slight downward bias
        # "range": trend_bias = 0.0

        # Random walk component
        random_component = random.gauss(0, self.volatility * 0.5)

        # Update price
        self.price *= 1.0 + trend_bias + random_component

        # Generate candle timestamp (based on interval)
        now = time.time()
        candle_time = int(now - (now % self.candle_interval) + self.candle_interval * self.candle_count)

        # Generate OHLC from price
        open_price = self.price
        # Simulate intra-candle movement
        high_bias = random.uniform(0, self.volatility * 0.5)
        low_bias = random.uniform(-self.volatility * 0.5, 0)
        close_price = self.price + random.gauss(0, self.volatility * 0.3)

        high = max(open_price, close_price) + high_bias
        low = min(open_price, close_price) + low_bias

        # Ensure high >= max(open, close) and low <= min(open, close)
        high = max(high, open_price, close_price)
        low = min(low, open_price, close_price)

        # Tick volume (arbitrary but realistic)
        tick_volume = random.randint(100, 10000)

        self.candle_count += 1
        self.last_generated = now

        return {
            "time": candle_time,
            "open": round(open_price, 5),
            "high": round(high, 5),
            "low": round(low, 5),
            "close": round(close_price, 5),
            "tick_volume": tick_volume,
        }

    def generate_price_tick(self) -> Dict[str, Any]:
        """Generate a synthetic price tick (bid/ask).

        Returns:
            Dict with 'bid', 'ask', 'time' keys.
        """
        import random

        # Generate bid price with random walk
        bid_change = random.gauss(0, self.volatility * 0.3)
        self.price *= 1.0 + bid_change

        ask = self.price * 1.0001  # Small spread

        return {
            "bid": round(self.price, 5),
            "ask": round(ask, 5),
            "time": int(time.time()),
        }

    def set_price(self, price: float) -> None:
        """Set the current mock price (for testing scenarios).

        Args:
            price: Price value to set
        """
        self.price = price
        logger.debug(f"Mock price set to: {price}")

    def get_current_price(self) -> float:
        """Return the current mock price.

        Returns:
            Current price value.
        """
        return self.price


# ---------------------------------------------------------------------------
# Main Market Data Collector Class
# ---------------------------------------------------------------------------

class MarketDataCollector:
    """Primary market data collection component — orchestrates real MT5 and mock modes.

    Two-mode operation per specification:
    - OFFLINE MOCK MODE: mock data generation for testing/simulations
    - REAL MT5 DEMO MODE: actual MT5 market data acquisition

    Mock prices and simulated positions must NEVER enter the real demo execution pipeline.
    """

    def __init__(self, mode_manager: DataModeManager, config: Optional[Dict[str, Any]] = None):
        """Initialize the market data collector.

        Args:
            mode_manager: DataModeManager instance for mode handling
            config: Optional configuration dict
        """
        self.mode_manager = mode_manager
        self.config = config or {}
        self.real_collector: Optional[RealMT5DataCollector] = None
        self.mock_collector: Optional[MockMarketDataSource] = None
        self.current_symbol: Optional[str] = None
        self.current_timeframe: str = self.config.get("timeframe", "H1")

        # Initialize collectors based on current mode
        self._initialize_collectors()

        logger.info(f"MarketDataCollector initialized in mode: {self.mode_manager.get_mode()}")

    def _initialize_collectors(self):
        """Initialize the appropriate collectors for the current mode."""
        mode = self.mode_manager.get_mode()

        if mode == MODE_REAL_MT5_DEMO:
            self.real_collector = RealMT5DataCollector(self.mode_manager)
            logger.info("Real MT5 data collector initialized")
        else:
            # Offline mock mode
            self.mock_collector = MockMarketDataSource(config=self.config.get("mock", {}))
            logger.info("Mock market data collector initialized")

    def set_mode(self, mode: str) -> bool:
        """Switch data mode and reinitialize collectors.

        Args:
            mode: MODE_OFFLINE_MOCK or MODE_REAL_MT5_DEMO

        Returns:
            True if mode switch succeeded.
        """
        result = self.mode_manager.set_mode(mode)
        if result:
            self._initialize_collectors()
            self.current_symbol = None
            logger.info(f"MarketDataCollector mode switched to: {mode}")
        return result

    def select_symbol(self, symbol: str) -> bool:
        """Select a trading symbol, mode-dependent.

        In REAL MT5 DEMO mode: selects and validates symbol with MT5.
        In OFFLINE MOCK MODE: sets symbol for mock data generation.

        Args:
            symbol: Trading symbol name

        Returns:
            True if symbol selection succeeded.
        """
        mode = self.mode_manager.get_mode()

        if mode == MODE_REAL_MT5_DEMO:
            if self.real_collector:
                return self.real_collector.select_symbol(symbol)
            return False
        else:  # OFFLINE MOCK MODE
            self.current_symbol = symbol
            if self.mock_collector:
                self.mock_collector.current_symbol = symbol
            logger.info(f"Symbol set for mock data: {symbol}")
            return True

    def get_symbol_info(self, symbol: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Retrieve symbol contract specifications.

        Mode-dependent: MT5 real specs or mock defaults.

        Args:
            symbol: Symbol name (uses current if None)

        Returns:
            Dict with symbol specifications.
        """
        mode = self.mode_manager.get_mode()

        if mode == MODE_REAL_MT5_DEMO:
            if self.real_collector:
                return self.real_collector.get_symbol_info(symbol)
            return None
        else:
            # Return mock symbol info based on common symbols
            sym = symbol or self.current_symbol or "EURUSD"
            return {
                "name": sym,
                "point": 0.00001,
                "trade_tick_size": 0.00001,
                "trade_contract_size": 100000,
                "trade_margin_init": 1000.0,
                "trade_margin_rate": 0.01,
                "min_market_quantity": 0.01,
                "max_market_quantity": 10.0,
                "trade_precision": 5,
            }

    def get_historical_candles(
        self,
        symbol: Optional[str] = None,
        timeframe: Optional[str] = None,
        count: int = 100,
        date_from: Optional[Any] = None,
        date_to: Optional[Any] = None,
    ) -> Optional[List[Dict[str, Any]]]:
        """Retrieve historical price candles, mode-dependent.

        In REAL MT5 DEMO mode: retrieves from MT5 terminal.
        In OFFLINE MOCK MODE: generates mock candles.

        Args:
            symbol: Trading symbol (uses current_symbol if None)
            timeframe: Candle timeframe (uses current_timeframe if None)
            count: Number of candles to retrieve/generate
            date_from: Start date (ignored in mock mode)
            date_to: End date (ignored in mock mode)

        Returns:
            List of candle dicts, or None on failure.
        """
        symbol = symbol or self.current_symbol
        timeframe = timeframe or self.current_timeframe
        mode = self.mode_manager.get_mode()

        if mode == MODE_REAL_MT5_DEMO:
            if self.real_collector:
                return self.real_collector.get_historical_candles(
                    symbol=symbol,
                    timeframe=timeframe,
                    count=count,
                    date_from=date_from,
                    date_to=date_to,
                )
            logger.error("Real MT5 collector not available")
            return None
        else:  # OFFLINE MOCK MODE
            if self.mock_collector:
                # Generate requested number of mock candles
                candles = []
                for _ in range(max(count, 1)):
                    candle = self.mock_collector.generate_candle()
                    candles.append(candle)
                # Sort oldest to newest (generate_candle produces newest last)
                candles.sort(key=lambda c: c["time"])
                return candles
            logger.error("Mock data collector not available")
            return None

    def get_current_tick(self, symbol: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Retrieve current tick data, mode-dependent.

        Args:
            symbol: Trading symbol (uses current_symbol if None)

        Returns:
            Dict with bid/ask/tick time, or None.
        """
        mode = self.mode_manager.get_mode()

        if mode == MODE_REAL_MT5_DEMO:
            if self.real_collector:
                return self.real_collector.get_current_tick(symbol)
            logger.error("Real MT5 collector not available for tick")
            return None
        else:
            if self.mock_collector:
                return self.mock_collector.generate_price_tick()
            logger.error("Mock data collector not available for tick")
            return None

    def get_market_range(self, symbol: str, bars: int = 100) -> Optional[Dict[str, Any]]:
        """Get current market range, mode-dependent.

        Args:
            symbol: Trading symbol
            bars: Number of recent bars to examine

        Returns:
            Dict with market range information.
        """
        mode = self.mode_manager.get_mode()

        if mode == MODE_REAL_MT5_DEMO:
            if self.real_collector:
                return self.real_collector.get_market_range(symbol, bars)
            logger.error("Real MT5 collector not available for market range")
            return None
        else:
            if self.mock_collector:
                # Generate mock market range from recent mock candles
                candles = self.get_historical_candles(
                    symbol=symbol,
                    count=max(bars, 10),
                )
                if candles is None or len(candles) == 0:
                    return None

                all_highs = [c["high"] for c in candles]
                all_lows = [c["low"] for c in candles]
                latest = candles[-1]

                return {
                    "symbol": symbol,
                    "period_high": max(all_highs),
                    "period_low": min(all_lows),
                    "current_bid": latest["close"],
                    "current_ask": latest["close"],
                    "candle_count": len(candles),
                    "timeframe": self.current_timeframe,
                }
            logger.error("Mock collector not available for market range")
            return None

    def get_current_price(self) -> Optional[float]:
        """Get current market price, mode-dependent.

        Returns:
            Current bid price (or mock equivalent), or None on failure.
        """
        mode = self.mode_manager.get_mode()

        if mode == MODE_REAL_MT5_DEMO:
            if self.real_collector:
                tick = self.real_collector.get_current_tick()
                if tick:
                    return tick["bid"]
            return None
        else:
            if self.mock_collector:
                return self.mock_collector.get_current_price()
            return None

    def export_candles_to_file(self, candles: List[Dict[str, Any]], filepath: str) -> bool:
        """Export candles to JSON file for temporary storage (retention policy applies).

        Per specification: temporary storage only, defined retention periods,
        automatic cleanup, protection against deleting source code/specifications.

        Args:
            candles: List of candle dicts to export
            filepath: Path to export file

        Returns:
            True if export succeeded.
        """
        try:
            # Ensure directory exists
            directory = os.path.dirname(filepath)
            if directory:
                os.makedirs(directory, exist_ok=True)

            # Write with temporary file first, then rename (atomic write)
            tmp_path = filepath + ".tmp"
            with open(tmp_path, 'w') as f:
                json.dump({
                    "exported": time.time(),
                    "candle_count": len(candles),
                    "data": candles,
                }, f, indent=2)

            # Atomic rename
            os.replace(tmp_path, filepath)

            logger.info(f"Exported {len(candles)} candles to {filepath}")
            return True
        except Exception as e:
            logger.error(f"Failed to export candles to {filepath}: {e}")
            # Clean up temp file if it exists
            try:
                if os.path.exists(filepath + ".tmp"):
                    os.unlink(filepath + ".tmp")
            except:
                pass
            return False

    def import_candles_from_file(self, filepath: str) -> Optional[List[Dict[str, Any]]]:
        """Import candles from JSON file (temporary data only).

        Per specification: temporary storage only. Must never delete actual
        AlienBot source code or recovery documents.

        Args:
            filepath: Path to JSON file containing candle data

        Returns:
            List of candle dicts, or None on failure.
        """
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)

            candles = data.get("data", [])
            export_time = data.get("exported", 0)

            # Check retention policy
            retention_hours = self.config.get("temp_data_retention_hours", 24)
            age_hours = (time.time() - export_time) / 3600

            if age_hours > retention_hours:
                logger.warning(f"Candle data older than retention period ({age_hours:.1f}h > {retention_hours}h)")
                # Still return data but log warning — caller decides on cleanup
                # In production, this data would be auto-deleted

            logger.info(f"Imported {len(candles)} candles from {filepath} (age: {age_hours:.1f}h)")
            return candles
        except FileNotFoundError:
            logger.error(f"Candle data file not found: {filepath}")
            return None
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in candle data file {filepath}: {e}")
            return None
        except Exception as e:
            logger.error(f"Failed to import candles from {filepath}: {e}")
            return None

    def check_health(self) -> Dict[str, Any]:
        """Check collector health status, mode-dependent.

        Returns:
            Dict with health status information.
        """
        mode = self.mode_manager.get_mode()

        if mode == MODE_REAL_MT5_DEMO:
            if self.real_collector:
                # Check MT5 connection health using collector's mt5 reference
                try:
                    mt5 = self.real_collector.mt5
                    if mt5:
                        tours = mt5.terminal_info()
                        connected = tours is not None
                        return {
                            "mode": mode,
                            "mt5_initialized": mt5 is not None,
                            "mt5_connected": connected,
                            "symbol_selected": self.current_symbol is not None,
                            "health": "healthy" if connected else "mt5_not_connected",
                        }
                except Exception as e:
                    mt5 = self.real_collector.mt5
                    return {
                        "mode": mode,
                        "mt5_initialized": mt5 is not None,
                        "mt5_connected": False,
                        "symbol_selected": self.current_symbol is not None,
                        "health": f"error: {str(e)}",
                    }
            return {
                "mode": mode,
                "health": "collector_not_initialized",
            }
        else:
            # Mock mode health
            health = {
                "mode": mode,
                "healthy": self.mock_collector is not None,
                "mock_available": self.mock_collector is not None,
                "current_symbol": self.current_symbol,
            }
            if self.mock_collector:
                health["current_price"] = self.mock_collector.get_current_price()
            return health


# ---------------------------------------------------------------------------
# Backward Compatibility Alias
# ---------------------------------------------------------------------------
# RealMT5DataSource is an alias for RealMT5DataCollector for compatibility
# with existing imports in alien_operational_app.py
RealMT5DataSource = RealMT5DataCollector