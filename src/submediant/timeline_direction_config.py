"""Offline authoring composition root; ordinary playback remains pinned."""
from .studio import StudioConfig
from .family_expression import FamilyExpressionOptions,ExpressionEvaluator
from .timeline_directions import TimelineDirectionCompiler

class TimelineDirectionConfig(StudioConfig):
    """Compose offline authoring composition root; ordinary playback remains pinned.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_family_expression_options()``: ``FamilyExpressionOptions()``.
        * ``get_expression_evaluator_class()``: ``ExpressionEvaluator``.
        * ``get_timeline_compiler_class()``: ``TimelineDirectionCompiler``."""
    def get_family_expression_options(self):return FamilyExpressionOptions()
    def get_expression_evaluator_class(self):return ExpressionEvaluator
    def get_timeline_compiler_class(self):return TimelineDirectionCompiler
    def configure(self):
        super().configure()
        self.register_instance(FamilyExpressionOptions,self.get_family_expression_options())
        self.register(ExpressionEvaluator,self.get_expression_evaluator_class(),singleton=True)
        self.register(TimelineDirectionCompiler,self.get_timeline_compiler_class(),singleton=True)
