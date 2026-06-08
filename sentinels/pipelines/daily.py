"""Daily sentiment analysis and backtest pipeline.

Implements automated workflow: news sentiment analysis → update strategy → run backtest.
"""
import logging
from typing import Optional
from datetime import datetime

from sentinels.pipeline.base import Pipeline, PipelineStep, PipelineContext
from sentinels.config import ConfigLoader, get_config
from sentinels.services.sentiment import SentimentService
from sentinels.services.backtest import BacktestService
from sentinels.engine.formatter import EnginePromptFormatter
from sentinels.engine.client import EngineClient


logger = logging.getLogger(__name__)


class SentimentAnalysisStep(PipelineStep):
    """Sentiment analysis step."""

    def __init__(self, config: Optional[ConfigLoader] = None):
        super().__init__("SentimentAnalysis")
        self.config = config or get_config()
        self.service = SentimentService(self.config)

    def execute(self, context: PipelineContext) -> bool:
        """Execute sentiment analysis."""
        self.logger.info("Running sentiment analysis...")

        target_date = context.get('target_date')
        user_id = context.get('user_id')

        result = self.service.analyze_for_date(
            target_date=target_date,
            user_id=user_id
        )

        context.set('sentiment_result', result)
        context.set('target_date', result.target_date)
        context.set('sentiment_metrics', result.metrics)

        self.logger.info(f"Sentiment analysis completed for {result.target_date}")
        self.logger.info(f"  Articles: {result.articles_count}")
        self.logger.info(f"  Sentiment: {result.sentiment_mean:+.4f}")
        self.logger.info(f"  Dispersion: {result.dispersion:.4f}")

        return True


class FormatPromptStep(PipelineStep):
    """Format prompt step."""

    def __init__(self):
        super().__init__("FormatPrompt")
        self.formatter = EnginePromptFormatter()

    def execute(self, context: PipelineContext) -> bool:
        """Format the engine prompt."""
        self.logger.info("Formatting prompt for Engine...")

        # Get sentiment metrics from context
        sentiment_metrics = context.get('sentiment_metrics')
        target_date = context.get('target_date')

        if not sentiment_metrics:
            self.logger.error("No sentiment metrics found in context")
            return False

        # Format
        prompt_text = self.formatter.format_for_engine(sentiment_metrics, target_date)

        # Store in context
        context.set('prompt_text', prompt_text)

        self.logger.info(f"Prompt formatted: {len(prompt_text)} characters")

        return True


class UpdateStrategyStep(PipelineStep):
    """Update engine strategy step."""

    def __init__(self, config: Optional[ConfigLoader] = None):
        super().__init__("UpdateStrategy")
        self.config = config or get_config()

    def execute(self, context: PipelineContext) -> bool:
        """Update the strategy prompt."""
        self.logger.info("Updating Engine strategy...")

        # Get prompt from context
        prompt_text = context.get('prompt_text')
        if not prompt_text:
            self.logger.error("No prompt text found in context")
            return False

        # Get or create the engine client
        client = context.get('engine_client')
        if not client:
            client = EngineClient(self.config.get_engine_url())
            client.token = self.config.get_engine_token()
            client.headers["Authorization"] = f"Bearer {client.token}"
            context.set('engine_client', client)

        # Get strategy id
        strategy_id = self.config.get_strategy_id()
        if not strategy_id:
            self.logger.error("No strategy_id configured")
            return False

        # Update strategy
        result = client.update_strategy_prompt(strategy_id, prompt_text)

        self.logger.info(f"Strategy updated: {result.get('name', strategy_id)}")

        return True

    def should_skip(self, context: PipelineContext) -> bool:
        """Skip if strategy update is disabled."""
        return context.get('skip_strategy_update', False)


class BacktestStep(PipelineStep):
    """Backtest step."""

    def __init__(self, config: Optional[ConfigLoader] = None):
        super().__init__("Backtest")
        self.config = config or get_config()
        self.service = None

    def execute(self, context: PipelineContext) -> bool:
        """Run the backtest."""
        self.logger.info("Starting backtest...")

        # Get or create the BacktestService
        if self.service is None:
            engine_client = context.get('engine_client')
            self.service = BacktestService(self.config, engine_client)

        # Use target date from context as part of run_id
        target_date = context.get('target_date', '')
        run_id = f"sentiment_{target_date.replace('-', '')}_{datetime.now().strftime('%H%M%S')}"

        # Run backtest
        result = self.service.run_complete_backtest(
            run_id=run_id,
            config_overrides=context.get('backtest_overrides', {}),
            save_results=False,
            verbose=True
        )

        # Store result in context
        context.set('backtest_result', result)
        context.set('run_id', result.run_id)

        self.logger.info(f"Backtest completed: {result.run_id}")
        self.logger.info(f"  Status: {result.status.get('state', 'unknown')}")

        return result.status.get('state') == 'completed'

    def should_skip(self, context: PipelineContext) -> bool:
        """Skip if backtest is disabled."""
        return context.get('skip_backtest', False)


class DailySentimentPipeline:
    """
    Daily sentiment analysis + backtest pipeline.
    """

    def __init__(
        self,
        config: Optional[ConfigLoader] = None,
        skip_backtest: bool = False,
        skip_strategy_update: bool = False
    ):
        """
        Initialize the pipeline.

        Args:
            config: configuration loader
            skip_backtest: whether to skip the backtest
            skip_strategy_update: whether to skip the strategy update
        """
        self.config = config or get_config()
        self.skip_backtest = skip_backtest
        self.skip_strategy_update = skip_strategy_update

        # Build the step list
        steps = [
            SentimentAnalysisStep(self.config),
            FormatPromptStep(),
            UpdateStrategyStep(self.config),
            BacktestStep(self.config)
        ]

        # Create the pipeline
        self.pipeline = Pipeline(
            name="DailySentimentPipeline",
            steps=steps,
            stop_on_error=True
        )

    def run(
        self,
        target_date: Optional[str] = None,
        user_id: Optional[int] = None,
        backtest_overrides: Optional[dict] = None
    ) -> PipelineContext:
        """
        Run the pipeline.

        Args:
            target_date: target date (YYYY-MM-DD); uses the latest date if None
            user_id: user id; uses the config value if None
            backtest_overrides: backtest config override parameters

        Returns:
            Pipeline context object
        """
        # Create the initial context
        context = PipelineContext({
            'target_date': target_date,
            'user_id': user_id,
            'skip_backtest': self.skip_backtest,
            'skip_strategy_update': self.skip_strategy_update,
            'backtest_overrides': backtest_overrides or {}
        })

        # Run the pipeline
        return self.pipeline.run(context)
