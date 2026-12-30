from rain import generate_drops


def test_rain_layout_is_sparse_and_varied_in_space_and_speed():
    drops = generate_drops()

    assert len(drops) == 180
    assert len({(round(drop[0], 1), round(drop[1], 1)) for drop in drops}) > 150
    assert len({round(drop[2], 1) for drop in drops}) > 10
    assert min(drop[4] for drop in drops) < 9
    assert max(drop[4] for drop in drops) > 12
