
import logging
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any
from dataclasses import dataclass

from sentinels.engine.client import EngineClient
from sentinels.config import ConfigLoader


logger = logging.getLogger(__name__)


@dataclass
class BacktestResult:
    run_id: str
    status: Dict[str, Any]
    results: Optional[Dict[str, Any]] = None
    saved_path: Optional[str] = None
    user_id: Optional[int] = None  # user id (used when comparing multiple users)


class BacktestService:
    DEFAULT_POLL_INTERVALS = {
        "1m": 5,
        "3m": 10,
        "5m": 10,
        "15m": 20,
        "1h": 30,
        "4h": 30,
    }
    
    def __init__(
        self, 
        config: Optional[ConfigLoader] = None,
        engine_client: Optional[EngineClient] = None
    ):
     
        if config is None:
            from sentinels.config import get_config
            config = get_config()
        
        self.config = config
        
        if engine_client is None:
            engine_client = EngineClient(self.config.get_engine_url())
            engine_client.token = self.config.get_engine_token()
            engine_client.headers["Authorization"] = f"Bearer {engine_client.token}"
        
        self.client = engine_client
    
    def build_config_from_settings(
        self,
        run_id: Optional[str] = None,
        start_ts: Optional[int] = None,
        end_ts: Optional[int] = None,
        **overrides
    ) -> Dict[str, Any]:

        # Generate run_id
        if run_id is None:
            run_id = f"bt_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Get the time range
        if start_ts is None or end_ts is None:
            config_start_ts, config_end_ts = self.config.get_backtest_date_range()
            start_ts = start_ts or config_start_ts
            end_ts = end_ts or config_end_ts
        
        # Get defaults from config, allowing overrides
        symbols = overrides.get('symbols', self.config.get_backtest_symbols())
        timeframes = overrides.get('timeframes', self.config.get_backtest_timeframes())
        decision_tf = overrides.get('decision_timeframe', self.config.get_decision_timeframe())
        decision_cadence = overrides.get('decision_cadence_nbars', self.config.get_decision_cadence())
        initial_balance = overrides.get('initial_balance', self.config.get_initial_balance())
        leverage_config = self.config.get_leverage_config()
        
        # Build the config
        config = self.client.build_backtest_config(
            run_id=run_id,
            symbols=symbols,
            start_ts=start_ts,
            end_ts=end_ts,
            strategy_id=self.config.get_strategy_id() or '',
            timeframes=timeframes,
            decision_timeframe=decision_tf,
            decision_cadence_nbars=decision_cadence,
            initial_balance=initial_balance,
            fee_bps=overrides.get('fee_bps', self.config.get('backtest.fee_bps', 5)),
            slippage_bps=overrides.get('slippage_bps', self.config.get('backtest.slippage_bps', 2)),
            btc_eth_leverage=leverage_config.get('btc_eth', 5),
            altcoin_leverage=leverage_config.get('altcoin', 5),
            prompt_variant=overrides.get('prompt_variant', self.config.get('backtest.prompt_variant', 'basic')),
            cache_ai=overrides.get('cache_ai', self.config.get('backtest.cache_ai', True)),
            replay_only=overrides.get('replay_only', self.config.get('backtest.replay_only', False)),
            custom_prompt=overrides.get('custom_prompt', ''),  # pass through the sentiment prompt
            ai_model_id=overrides.get('ai_model_id', self.config.get('engine.ai_model_id', ''))  # AI model id
        )
        
        return config
    
    def start_backtest(
        self,
        config: Dict[str, Any],
        verbose: bool = True
    ) -> str:

        if verbose:
            logger.info("=" * 70)
            logger.info("Starting backtest...")
            logger.info(f"  Run ID: {config.get('run_id', 'unknown')}")
            logger.info(f"  Symbols: {config.get('symbols', [])}")
            logger.info(f"  Timeframes: {config.get('timeframes', [])}")
            logger.info(f"  Decision TF: {config.get('decision_timeframe', 'N/A')}")
            logger.info("=" * 70)
        
        
        # Start the backtest
        response = self.client.start_backtest(config)
        run_id = response.get('run_id') or config.get('run_id')
        
        if verbose:
            logger.info(f"Backtest started: {run_id}")
        
        return run_id

    def _resolve_poll_interval(
        self,
        decision_timeframe: Optional[str] = None,
        interval: Optional[int] = None,
    ) -> int:
        """Resolve polling interval with per-run overrides and sensible defaults."""
        if interval is not None:
            return max(1, int(interval))

        configured_interval = self.config.get("backtest.poll_interval_seconds")
        if configured_interval is not None:
            return max(1, int(configured_interval))

        timeframe = decision_timeframe or self.config.get_decision_timeframe()
        configured_by_tf = self.config.get("backtest.poll_interval_by_timeframe", {})
        if isinstance(configured_by_tf, dict):
            tf_interval = configured_by_tf.get(timeframe)
            if tf_interval is not None:
                return max(1, int(tf_interval))

        return self.DEFAULT_POLL_INTERVALS.get(timeframe, 15)
    
    def wait_for_completion(
        self,
        run_id: str,
        timeout: int = 3600,
        interval: Optional[int] = None,
        decision_timeframe: Optional[str] = None,
        verbose: bool = True
    ) -> Dict[str, Any]:

        interval = self._resolve_poll_interval(
            decision_timeframe=decision_timeframe,
            interval=interval,
        )
        
        return self.client.wait_for_completion(
            run_id=run_id,
            timeout=timeout,
            interval=interval,
            verbose=verbose
        )
    
    def get_results(self, run_id: str) -> Dict[str, Any]:

        return self.client.get_backtest_results(run_id)
    
    def save_results(
        self,
        run_id: str,
        results: Dict[str, Any],
        output_dir: Optional[str] = None
    ) -> str:

        if output_dir is None:
            output_dir = self.config.get_results_dir()
        
        # Ensure the output directory exists
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Save results
        result_file = output_path / f"{run_id}_results.json"
        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Results saved to: {result_file}")
        return str(result_file)
    
    def run_complete_backtest(
        self,
        run_id: Optional[str] = None,
        config_overrides: Optional[Dict[str, Any]] = None,
        user_id: Optional[int] = None,
        save_results: bool = True,
        verbose: bool = True
    ) -> BacktestResult:
        """
        Run the full backtest workflow
        
        Args:
            run_id: backtest run id
            config_overrides: config overrides
            user_id: user id (used to label/distinguish multi-user comparisons)
            save_results: whether to save results
            verbose: whether to emit verbose logs
        
        Returns:
            BacktestResult
        """
        # Build the config
        config_overrides = config_overrides or {}
        poll_interval_seconds = config_overrides.get("poll_interval_seconds")
        
        # If a user_id is given, add it to the run_id
        if user_id and run_id:
            run_id = f"{run_id}_U{user_id}"
        
        config = self.build_config_from_settings(run_id=run_id, **config_overrides)
        actual_run_id = config['run_id']
        
        if verbose and user_id:
            logger.info(f"  user_id: {user_id}")
        
        # Start the backtest
        self.start_backtest(config, verbose=verbose)
        
        # Wait for completion
        status = self.wait_for_completion(
            actual_run_id,
            interval=poll_interval_seconds,
            decision_timeframe=config.get("decision_timeframe"),
            verbose=verbose,
        )
        
        # Get the results
        results = None
        saved_path = None
        
        if status.get('state') == 'completed':
            try:
                results = self.get_results(actual_run_id)
                
                if save_results:
                    saved_path = self.save_results(actual_run_id, results)
            except Exception as e:
                logger.warning(f"Failed to get or save results: {e}")
        
        return BacktestResult(
            run_id=actual_run_id,
            status=status,
            results=results,
            saved_path=saved_path,
            user_id=user_id
        )
