def pytest_addoption(parser):
    parser.addoption("--slow", action="store_true", help="also run the cross-validation retraining test")
