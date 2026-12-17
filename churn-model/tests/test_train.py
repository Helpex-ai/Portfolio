from train import make_data, train

def test_model_beats_random():
    _, auc = train(make_data(2000))
    assert auc > 0.7
