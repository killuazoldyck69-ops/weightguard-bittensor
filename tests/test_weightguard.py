import math, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from weightguard import analyze, load_weights, cap_and_normalize, simulate

def test_load_formats():
    assert load_weights('{"uids":[1,2],"weights":[0.5,0.5]}') == [(1, .5), (2, .5)]
    assert load_weights('{"1":0.5,"2":0.5}') == [(1, .5), (2, .5)]
    assert load_weights('[{"uid":1,"weight":0.5}]') == [(1, .5)]
    assert load_weights('uid,weight\n1,0.5\n') == [(1, .5)]

def test_concentration_warn():
    r = analyze([(0, .42), (1, .18), (2, .4)])
    assert r.verdict == "WARN" and r.top1_share == .42

def test_errors_fail():
    r = analyze([(0, -1), (0, float("nan")), (999, .5)], max_uid=255)
    codes = {i.code for i in r.issues}
    assert r.verdict == "FAIL" and {"duplicate_uid", "negative", "non_finite", "uid_out_of_range"} <= codes

def test_churn():
    r = analyze([(0, 1.0)], prev=[(1, 1.0)])
    assert r.churn["turnover"] == 1.0 and r.churn["added"] == [0] and r.churn["removed"] == [1]

def test_fix_caps_and_sums():
    fixed = dict(cap_and_normalize([(0, .9), (1, .05), (2, .05)], cap=.4))
    assert abs(sum(fixed.values()) - 1) < 1e-9 and max(fixed.values()) <= .4 + 1e-9

def test_simulate_pool():
    rows = simulate([(0, 3), (1, 1)], pool=8)
    assert rows[0]["reward"] == 6.0 and rows[1]["reward"] == 2.0

def test_healthy_pass():
    r = analyze([(i, 0.1) for i in range(10)])
    assert r.verdict == "PASS" and abs(r.effective_n - 10) < 1e-6
