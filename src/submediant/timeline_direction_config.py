"""Offline authoring composition root; ordinary playback remains pinned."""
from .studio import StudioConfig
from .family_expression import FamilyExpressionOptions,ExpressionEvaluator
from .timeline_directions import TimelineDirectionCompiler

class TimelineDirectionConfig(StudioConfig):
    def get_family_expression_options(self):return FamilyExpressionOptions()
    def get_expression_evaluator_class(self):return ExpressionEvaluator
    def get_timeline_compiler_class(self):return TimelineDirectionCompiler
    def configure(self):
        super().configure()
        self.register_instance(FamilyExpressionOptions,self.get_family_expression_options())
        self.register(ExpressionEvaluator,self.get_expression_evaluator_class(),singleton=True)
        self.register(TimelineDirectionCompiler,self.get_timeline_compiler_class(),singleton=True)
