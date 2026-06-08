#!/usr/bin/env python3
"""
Engine API Client
Wraps all engine HTTP API calls
"""
import requests
import time
import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class EngineClient:
    """Client for Engine HTTP API."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        """
        Initialize Engine client.
        
        Args:
            base_url: Engine API base URL
        """
        self.base_url = base_url.rstrip('/')
        self.token: Optional[str] = None
        self.headers = {
            "Content-Type": "application/json"
        }
        # Disable proxy for localhost/127.0.0.1 connections
        # This allows system proxy for external APIs (HuggingFace, Binance)
        # while bypassing proxy for local Engine API
        if 'localhost' in base_url or '127.0.0.1' in base_url:
            self.proxies = {'http': None, 'https': None}
        else:
            self.proxies = None  # Use system proxy settings
    
    def login(self, email: str, password: str) -> str:
        """
        Login to Engine and get authentication token.
        
        Args:
            email: User email
            password: User password
        
        Returns:
            Authentication token
        
        Raises:
            requests.HTTPError: If login fails
        """
        url = f"{self.base_url}/api/login"
        payload = {
            "email": email,
            "password": password
        }
        
        response = requests.post(url, json=payload, headers=self.headers, proxies=self.proxies)
        response.raise_for_status()
        
        data = response.json()
        self.token = data.get("token")
        
        if not self.token:
            raise ValueError("No token received from login response")
        
        # Update headers with token
        self.headers["Authorization"] = f"Bearer {self.token}"
        
        print(f"[OK] Logged in successfully")
        return self.token
    
    def get_strategies(self) -> List[Dict]:
        """
        Get all strategies for current user.
        
        Returns:
            List of strategy configuration dicts
        """
        url = f"{self.base_url}/api/strategies"
        
        response = requests.get(url, headers=self.headers, proxies=self.proxies)
        response.raise_for_status()
        
        data = response.json()
        return data.get('strategies', [])
    
    def get_strategy(self, strategy_id: str) -> Dict:
        """
        Get strategy configuration.
        
        Args:
            strategy_id: Strategy ID
        
        Returns:
            Strategy configuration dict
        """
        url = f"{self.base_url}/api/strategies/{strategy_id}"
        
        response = requests.get(url, headers=self.headers, proxies=self.proxies)
        response.raise_for_status()
        
        return response.json()
    
    def update_strategy_prompt(self, strategy_id: str, custom_prompt: str) -> Dict:
        """
        Update strategy's CustomPrompt.
        
        Args:
            strategy_id: Strategy ID
            custom_prompt: New custom prompt text
        
        Returns:
            Updated strategy data
        """
        # First, get current strategy
        strategy = self.get_strategy(strategy_id)
        
        # Get config (already a dict from API)
        config = strategy.get("config", {})
        
        # Update custom_prompt
        config["custom_prompt"] = custom_prompt
        
        # Update strategy - API expects full strategy object
        url = f"{self.base_url}/api/strategies/{strategy_id}"
        payload = {
            "name": strategy.get("name", ""),
            "description": strategy.get("description", ""),
            "config": config,  # Send as dict, not JSON string
            "is_public": strategy.get("is_public", False),
            "config_visible": strategy.get("config_visible", True)
        }
        
        response = requests.put(url, json=payload, headers=self.headers, proxies=self.proxies)
        response.raise_for_status()
        
        return response.json()
    
    def build_backtest_config(
        self,
        run_id: str,
        symbols: List[str],
        start_ts: int,
        end_ts: int,
        strategy_id: str = "",
        timeframes: List[str] = None,
        decision_timeframe: str = "3m",
        decision_cadence_nbars: int = 20,
        initial_balance: float = 1000.0,
        fee_bps: float = 5.0,
        slippage_bps: float = 2.0,
        btc_eth_leverage: int = 5,
        altcoin_leverage: int = 5,
        prompt_variant: str = "basic",
        cache_ai: bool = True,
        replay_only: bool = False,
        custom_prompt: str = "",
        ai_model_id: str = ""
    ) -> Dict:
        """
        Build a complete backtest configuration.
        
        Args:
            run_id: Unique backtest run ID
            symbols: List of trading pairs (e.g. ["BTCUSDT", "ETHUSDT"])
            start_ts: Start timestamp in seconds
            end_ts: End timestamp in seconds
            strategy_id: Optional strategy ID to use saved strategy
            timeframes: Time periods (default: ["3m", "4h"])
            decision_timeframe: Decision period (default: "3m")
            decision_cadence_nbars: Bars per decision (default: 20)
            initial_balance: Starting balance in USDT (default: 1000)
            fee_bps: Trading fee in basis points (default: 5 = 0.05%)
            slippage_bps: Slippage in basis points (default: 2 = 0.02%)
            btc_eth_leverage: Leverage for BTC/ETH (default: 5)
            altcoin_leverage: Leverage for altcoins (default: 5)
            prompt_variant: Strategy style - basic/aggressive/conservative/scalping
            cache_ai: Reuse AI cache (default: True)
            replay_only: Replay mode only (default: False)
            custom_prompt: Custom prompt text to inject
            ai_model_id: AI model ID to use (e.g., "xxx_qwen", "xxx_deepseek")
        
        Returns:
            Complete backtest configuration dict
        """
        if timeframes is None:
            timeframes = ["3m", "4h"]
        
        config = {
            "run_id": run_id,
            "symbols": symbols,
            "timeframes": timeframes,
            "decision_timeframe": decision_timeframe,
            "decision_cadence_nbars": decision_cadence_nbars,
            "start_ts": start_ts,
            "end_ts": end_ts,
            "initial_balance": initial_balance,
            "fee_bps": fee_bps,
            "slippage_bps": slippage_bps,
            "prompt_variant": prompt_variant,
            "cache_ai": cache_ai,
            "replay_only": replay_only,
            "leverage": {
                "btc_eth_leverage": btc_eth_leverage,
                "altcoin_leverage": altcoin_leverage
            }
        }
        
        if strategy_id:
            config["strategy_id"] = strategy_id
        
        if custom_prompt:
            config["custom_prompt"] = custom_prompt
        
        if ai_model_id:
            config["ai_model_id"] = ai_model_id
        
        return config
    
    def start_backtest(self, config: Dict) -> Dict:
        """
        Start a backtest.
        
        Args:
            config: Backtest configuration dict (use build_backtest_config to create)
        
        Returns:
            Backtest metadata including run_id
        """
        url = f"{self.base_url}/api/backtest/start"
        payload = {"config": config}
        
        response = requests.post(url, json=payload, headers=self.headers, proxies=self.proxies)
        
        # Print detailed error for debugging
        if response.status_code >= 400:
            print(f"\n[FAIL] Backtest Start Failed:")
            print(f"   Status: {response.status_code}")
            print(f"   URL: {url}")
            try:
                error_data = response.json()
                print(f"   Error: {json.dumps(error_data, indent=2)}")
            except:
                print(f"   Response: {response.text}")
        
        response.raise_for_status()
        
        return response.json()
    
    def get_backtest_status(self, run_id: str) -> Dict:
        """
        Get backtest status.
        
        Args:
            run_id: Backtest run ID
        
        Returns:
            Status dict with state, progress, etc.
        """
        url = f"{self.base_url}/api/backtest/status"
        params = {"run_id": run_id}
        
        response = requests.get(url, params=params, headers=self.headers, proxies=self.proxies)
        response.raise_for_status()
        
        return response.json()
    
    def wait_for_completion(
        self,
        run_id: str,
        timeout: int = 3600,
        interval: int = 5,
        verbose: bool = True
    ) -> Dict[str, Any]:
        """
        Wait for backtest to complete.
        
        Args:
            run_id: Backtest run ID
            timeout: Maximum wait time in seconds
            interval: Polling interval in seconds
            verbose: Print progress updates
        
        Returns:
            Final status dictionary with state, progress, etc.
        
        Raises:
            TimeoutError: If backtest doesn't complete in time
            RuntimeError: If backtest fails
        """
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            status = self.get_backtest_status(run_id)
            state = status.get("state", "unknown")
            progress = status.get("progress_pct", 0)  # Fixed: API returns progress_pct not progress
            
            if verbose:
                timestamp = datetime.now().strftime("%H:%M:%S")
                print(f"[{timestamp}] State: {state:12s} | Progress: {progress:5.1f}%")
            
            if state == "completed":
                if verbose:
                    print("[OK] Backtest completed successfully")
                return status
            elif state == "failed":
                error = status.get("error", "Unknown error")
                raise RuntimeError(f"Backtest failed: {error}")
            
            time.sleep(interval)
        
        raise TimeoutError(f"Backtest did not complete within {timeout} seconds")
    
    def get_backtest_metrics(self, run_id: str) -> Dict:
        """
        Get backtest performance metrics.
        
        Args:
            run_id: Backtest run ID
        
        Returns:
            Metrics dict (Sharpe, drawdown, win_rate, etc.)
        """
        url = f"{self.base_url}/api/backtest/metrics"
        params = {"run_id": run_id}
        
        response = requests.get(url, params=params, headers=self.headers, proxies=self.proxies)
        response.raise_for_status()
        
        return response.json()
    
    def get_backtest_trades(self, run_id: str) -> List[Dict]:
        """
        Get backtest trade history.
        
        Args:
            run_id: Backtest run ID
        
        Returns:
            List of trade dicts
        """
        url = f"{self.base_url}/api/backtest/trades"
        params = {"run_id": run_id}
        
        response = requests.get(url, params=params, headers=self.headers, proxies=self.proxies)
        response.raise_for_status()
        
        return response.json()
    
    def get_backtest_equity(self, run_id: str) -> List[Dict]:
        """
        Get backtest equity curve.
        
        Args:
            run_id: Backtest run ID
        
        Returns:
            List of equity points
        """
        url = f"{self.base_url}/api/backtest/equity"
        params = {"run_id": run_id}
        
        response = requests.get(url, params=params, headers=self.headers, proxies=self.proxies)
        response.raise_for_status()
        
        return response.json()
    
    def stop_backtest(self, run_id: str) -> Dict:
        """
        Stop a running backtest.
        
        Args:
            run_id: Backtest run ID
        
        Returns:
            Response dict
        """
        url = f"{self.base_url}/api/backtest/stop"
        payload = {"run_id": run_id}
        
        response = requests.post(url, json=payload, headers=self.headers, proxies=self.proxies)
        response.raise_for_status()
        
        return response.json()
    
    def delete_backtest(self, run_id: str) -> bool:
        """
        Delete backtest data (clean up old data to avoid contamination on re-runs).
        
        Args:
            run_id: Backtest run ID
        
        Returns:
            True if deleted successfully, False otherwise
        """
        try:
            url = f"{self.base_url}/api/backtest/delete"
            payload = {"run_id": run_id}
            
            response = requests.post(url, json=payload, headers=self.headers, proxies=self.proxies, timeout=10)
            return response.status_code == 200
        except Exception as e:
            logger.debug(f"Delete backtest {run_id} failed (may not exist): {e}")
            return False  # a failed delete should not block the main flow
    
    def get_backtest_results(self, run_id: str) -> Dict:
        """
        Get complete backtest results (metrics + trades + equity).
        
        Args:
            run_id: Backtest run ID
        
        Returns:
            Complete results dict with metrics, trades, and equity
        """
        results = {
            "run_id": run_id,
            "metrics": {},
            "trades": [],
            "equity": []
        }
        
        try:
            results["metrics"] = self.get_backtest_metrics(run_id)
        except Exception as e:
            logger.warning(f"Failed to get metrics: {e}")
        
        try:
            results["trades"] = self.get_backtest_trades(run_id)
        except Exception as e:
            logger.warning(f"Failed to get trades: {e}")
        
        try:
            results["equity"] = self.get_backtest_equity(run_id)
        except Exception as e:
            logger.warning(f"Failed to get equity: {e}")
        
        return results


# Convenience function for quick testing
def test_connection(base_url: str = "http://localhost:8000"):
    """
    Test Engine API connection.
    
    Args:
        base_url: Engine API base URL
    """
    # Disable proxy for localhost connections
    proxies = {'http': None, 'https': None} if ('localhost' in base_url or '127.0.0.1' in base_url) else None
    try:
        response = requests.get(f"{base_url}/api/health", timeout=5, proxies=proxies)
        response.raise_for_status()
        print(f"Engine API is reachable at {base_url}")
        return True
    except Exception as e:
        print(f"Cannot reach Engine API at {base_url}: {e}")
        return False


if __name__ == "__main__":
    # Test connection
    test_connection()

