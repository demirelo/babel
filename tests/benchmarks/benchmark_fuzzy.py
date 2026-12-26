"""Fuzzy lookups against a prebuilt index, excluding catalog I/O."""

import pytest

from babel.messages.catalog import _FuzzyMatcher


def test_near_duplicates(benchmark):
    # Control case: the count check and the first scores suffice.
    matcher = _FuzzyMatcher([f'Status label for project {i:05d}.' for i in range(300)])
    queries = [f'Status label for project {i:05d}!' for i in range(10)]
    results = benchmark(lambda: [matcher.get_close_matches(q) for q in queries])
    assert results == [[q[:-1] + '.'] for q in queries]


def test_reordered_candidates(benchmark):
    # Every candidate has the same character counts as the query.
    word = 'abcdefghijklmnopqrstuvwxyz'
    matcher = _FuzzyMatcher([word[i:] + word[:i] for i in range(1, len(word))])
    # Both one-place rotations tie. The lexicographically greater one wins.
    assert benchmark(matcher.get_close_matches, word) == [word[-1:] + word[:-1]]


def test_loose_bounds(benchmark):
    # LCS length 12, but SequenceMatcher matches only 8 of 16 characters.
    matcher = _FuzzyMatcher(['abcbbbbcbcbbcba' + chr(0x8000 + i) for i in range(60)])
    queries = ['babcbbcbbcbbacb' + chr(0x7000 + i) for i in range(10)]
    assert benchmark(lambda: [matcher.get_close_matches(q) for q in queries]) == [[]] * 10


@pytest.mark.parametrize('count', [1, 3])
def test_long_distinct_characters(benchmark, count):
    word = ''.join(map(chr, range(0x4000, 0x4800)))
    half = len(word) // 2
    nearest = word[1:] + '!'
    candidates = [word[::-1], word[:half][::-1] + word[half:][::-1], nearest]
    matcher = _FuzzyMatcher(candidates[:count])
    expected = [] if count == 1 else [nearest]
    assert benchmark(matcher.get_close_matches, word) == expected
