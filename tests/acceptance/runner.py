"""Compare observations from explicitly exposed domain operations."""
import inspect
import operator
from math import isfinite
from numbers import Real

from . import playback, player, wind
from .catalog import Story, Step, number
from .playback import PlaybackActions
from .player import PlayerActions
from .wind import WindActions


def matches(actual, op, target):
    if number(target):
        if not isinstance(actual, Real) or isinstance(actual, bool) or not isfinite(actual):
            return False
        compare = {"eq": operator.eq, "gt": operator.gt, "gte": operator.ge,
                   "lt": operator.lt, "lte": operator.le}
        return compare[op](actual, target)
    return type(actual) is type(target) and actual == target


class Runner:
    def __init__(self, winds: WindActions, limbs: PlayerActions, studio: PlaybackActions):
        self.domains = ((winds, wind.VERBS), (limbs, player.VERBS), (studio, playback.VERBS))

    def operation(self, step: Step):
        owners = [domain for domain, verbs in self.domains if step.verb in verbs]
        if len(owners) != 1:
            raise ValueError(f"unknown or ambiguous operation {step.verb}")
        method = getattr(owners[0], step.verb)
        signature = inspect.signature(method)
        bound = signature.bind(**step.arguments)
        for key, value in bound.arguments.items():
            kind = signature.parameters[key].annotation
            if kind in (bool, int, str) and type(value) is not kind:
                raise ValueError(f"{key} requires {kind.__name__}")
            if kind is float and not number(value):
                raise ValueError(f"{key} requires a number")
        return method

    def run(self, story: Story):
        for index, step in enumerate(story.steps, 1):
            label = f"{story.id} step {index} {step.verb}"
            try:
                result = self.operation(step)(**step.arguments)
            except Exception as exc:
                raise AssertionError(f"{label}: {exc}") from exc
            for metric, rule in step.expectations.items():
                [(op, target)] = rule.items()
                if metric not in result or not matches(result[metric], op, target):
                    raise AssertionError(f"{label}: expected {metric} {op} {target!r}, "
                                         f"observed {result.get(metric, '<missing>')!r}")
