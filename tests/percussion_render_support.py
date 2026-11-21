"""Resolve standalone kit collaborators through the same Config as studios."""
from pyiv import get_injector
from submediant.percussion_config import PercussionConfig
from submediant.percussion_factory import PercussionKitFactory

def kit_factory(): return get_injector(PercussionConfig()).inject(PercussionKitFactory)
