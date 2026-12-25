"""Executable acceptance suite for unittest discovery."""
import unittest

from acceptance.catalog import read_stories
from acceptance.config import new_runner


class StoryTests(unittest.TestCase):
    def test_persona_tasks(self):
        for story in read_stories():
            with self.subTest(story=story.id):
                new_runner().run(story)
