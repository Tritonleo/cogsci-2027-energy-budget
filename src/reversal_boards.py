"""Exploratory board-level checks, added after scoring all three models."""
from check import emit_csv
from count_reversal import OUT, PLAN
from score_count_reversal import observations


def summarize_boards(size):
    _, rows = observations(size)
    rewards = [r for r in rows if r['kind'] == 'reward']
    boards = []
    for board in sorted({r['board'] for r in rewards}):
        pair = [r for r in rewards if r['board'] == board]
        assert len(pair) == 2 and {r['goal'] for r in pair} == {0, 1}
        assert len({r['rule'] for r in pair}) == 1
        assert len({r['seed'] for r in pair}) == 1
        assert len({r['prediction'] for r in pair}) == 2
        agree = {r['prediction'] == r['new_gold'] for r in pair}
        assert len(agree) == 1
        complete = [r for r in pair if r['triple']]
        boards.append(dict(
            size=size, board=board, prediction_matches_gold=agree.pop(),
            complete_triples=len(complete),
            rule_changes=sum(r['rule_changed'] for r in complete),
            number_changes=sum(r['flipped'] for r in complete),
            valid_new=sum(r['valid'] for r in pair),
            predicted_new=sum(r['reversed'] == r['prediction'] for r in pair),
            correct_new=sum(r['reversed'] == r['new_gold'] for r in pair),
        ))
    assert len(boards) == 8 and sum(r['prediction_matches_gold'] for r in boards) == 4
    return boards


if __name__ == '__main__':
    emit_csv(OUT / 'reversal_boards.csv',
             [r for size in PLAN['models'] for r in summarize_boards(size)])
