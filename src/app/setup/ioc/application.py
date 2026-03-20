from dishka import Provider, Scope, provide
from nats.aio.client import Client as NatsClient

from app.application.commands.process_question import ProcessQuestionHandler
from app.application.common.ports.answer_token_publisher import AnswerTokenPublisher
from app.application.common.ports.message_result_writer import MessageResultWriter
from app.application.common.ports.message_status_writer import MessageStatusWriter
from app.application.common.ports.rag_pipeline import RagPipeline
from app.presentation.messaging.nats_consumer import NatsQuestionConsumer
from app.setup.config.settings import WorkerSettings


class ApplicationProvider(Provider):
    scope = Scope.APP

    @provide
    def process_question_handler(
        self,
        status_writer: MessageStatusWriter,
        result_writer: MessageResultWriter,
        token_publisher: AnswerTokenPublisher,
        rag_pipeline: RagPipeline,
    ) -> ProcessQuestionHandler:
        return ProcessQuestionHandler(
            status_writer=status_writer,
            result_writer=result_writer,
            token_publisher=token_publisher,
            rag_pipeline=rag_pipeline,
        )

    @provide
    def nats_consumer(
        self,
        nats_client: NatsClient,
        handler: ProcessQuestionHandler,
        settings: WorkerSettings,
    ) -> NatsQuestionConsumer:
        return NatsQuestionConsumer(
            nats_client=nats_client,
            handler=handler,
            subject=settings.nats_subject_questions,
            queue_group=settings.nats_queue_group,
        )
