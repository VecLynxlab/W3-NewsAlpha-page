#!/usr/bin/env python3
import sys
from pathlib import Path
import argparse
import logging
from datetime import datetime, timedelta

# Add the project path
sys.path.insert(0, str(Path(__file__).parent.parent))

def setup_logging(level: str = "INFO"):
    """Configure logging."""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Engine Backtest Standalone Launcher"
    )
    parser.add_argument(
        '--run-id',
        type=str,
        help='Custom run ID. If not specified, auto-generated.'
    )
    parser.add_argument(
        '--days',
        type=float,
        help='Backtest duration in days (overrides config)'
    )
    parser.add_argument(
        '--start-date',
        type=str,
        help='Start date (YYYY-MM-DD, overrides --days)'
    )
    parser.add_argument(
        '--end-date',
        type=str,
        help='End date (YYYY-MM-DD, default: now)'
    )
    parser.add_argument(
        '--symbols',
        nargs='+',
        help='Trading symbols (e.g., BTCUSDT ETHUSDT)'
    )
    parser.add_argument(
        '--timeframes',
        nargs='+',
        help='Data timeframes (e.g., 1m 5m 15m)'
    )
    parser.add_argument(
        '--decision-tf',
        type=str,
        help='Decision timeframe (e.g., 1m, 15m, 1h)'
    )
    parser.add_argument(
        '--decision-cadence',
        type=int,
        help='Decision cadence in bars (how many bars between AI decisions)'
    )
    parser.add_argument(
        '--no-save',
        action='store_true',
        help='Ignored in the public release; result files are not saved'
    )
    parser.add_argument(
        '--log-level',
        type=str,
        default='INFO',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        help='Logging level'
    )
    
    args = parser.parse_args()
    
    # Configure logging
    setup_logging(args.log_level)

    from sentinels.services.backtest import BacktestService
    from sentinels.config import get_config
    
    # Load config
    config = get_config()
    
    # Build config override parameters
    overrides = {}
    
    if args.symbols:
        overrides['symbols'] = args.symbols
    
    if args.timeframes:
        overrides['timeframes'] = args.timeframes
    
    if args.decision_tf:
        overrides['decision_timeframe'] = args.decision_tf
    
    if args.decision_cadence:
        overrides['decision_cadence_nbars'] = args.decision_cadence
    
    # Handle the time range
    start_ts = None
    end_ts = None
    
    if args.end_date:
        end_date = datetime.strptime(args.end_date, '%Y-%m-%d')
        end_ts = int(end_date.timestamp())
    else:
        end_ts = int(datetime.now().timestamp())
    
    if args.start_date:
        start_date = datetime.strptime(args.start_date, '%Y-%m-%d')
        start_ts = int(start_date.timestamp())
    elif args.days:
        start_date = datetime.fromtimestamp(end_ts) - timedelta(days=args.days)
        start_ts = int(start_date.timestamp())

    if start_ts is not None:
        overrides['start_ts'] = start_ts

    if end_ts is not None:
        overrides['end_ts'] = end_ts
    
    # Create the backtest service
    service = BacktestService(config)
    
    try:
        # Run the backtest
        result = service.run_complete_backtest(
            run_id=args.run_id,
            config_overrides=overrides if overrides else None,
            save_results=False,
            verbose=True
        )
        
        # Print a results summary
        print("\n" + "=" * 70)
        print("Backtest Execution Summary")
        print("=" * 70)
        print(f"  Run ID: {result.run_id}")
        print(f"  Status: {result.status.get('state', 'unknown')}")
        
        if result.status.get('state') == 'completed':
            if result.results:
                metrics = result.results.get('metrics', {})
                if metrics:
                    print(f"  Total PnL: {metrics.get('total_pnl', 'N/A')}")
                    print(f"  Total Trades: {metrics.get('total_trades', 'N/A')}")
                    print(f"  Win Rate: {metrics.get('win_rate', 'N/A')}")
            
            if result.saved_path:
                print(f"  Results Saved: {result.saved_path}")
            
            print("  [OK] Backtest completed successfully")
        else:
            print(f"  [!] Backtest ended with state: {result.status.get('state')}")
        
        print("=" * 70)
        
        # Return the status code
        return 0 if result.status.get('state') == 'completed' else 1
    
    except Exception as e:
        logging.error(f"Backtest failed: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
