import numpy as np
import pytest
from trading_engine.indicators.Filtro_Momentum import (
    momentum_roc, momentum_ema, momentum_conditions,
    evaluate_momentum_block, evaluate_momentum_global,
    BUY_CONDITIONS, SELL_CONDITIONS,
)


def test_roc():
    np.testing.assert_allclose(momentum_roc([100, 110, 90, 120], 2),
                               [np.nan, np.nan, -10, 100*(120/110-1)])


def test_ema_seed_and_warmup():
    np.testing.assert_allclose(momentum_ema([np.nan, 2, 4, 8], 2),
                               [np.nan, np.nan, 10/3, 58/9])


def test_invalid_prices_and_ema_reset():
    np.testing.assert_allclose(momentum_roc([100, 0, 110, np.inf, 120, 132], 1),
                               [np.nan]*5+[10])
    np.testing.assert_allclose(momentum_ema([2,4,np.nan,6,8], 2),
                               [np.nan,10/3,np.nan,np.nan,22/3])


@pytest.mark.parametrize('period', [0,-1,True,1.5,'2'])
@pytest.mark.parametrize('fn', [momentum_roc,momentum_ema])
def test_invalid_period(fn, period):
    with pytest.raises(ValueError):
        fn([1,2], period)


def test_period_one_and_empty():
    np.testing.assert_allclose(momentum_ema([np.nan, -2, 0, 4],1), [np.nan,-2,0,4])
    assert len(momentum_roc([], 14)) == 0
    assert len(momentum_ema([], 9)) == 0


@pytest.mark.parametrize('a,b,expected', [
    ([-2,0,2],[-1,0,1], {'cross_zero_up','positive','ascending','cross_ema_up','above_ema','ema_positive','ema_ascending'}),
    ([2,0,-2],[1,0,-1], {'cross_zero_down','negative','descending','cross_ema_down','below_ema','ema_negative','ema_descending'}),
    ([2,-2,-1],[0,0,0], {'negative','ascending','minimum','below_ema'}),
    ([-2,2,1],[0,0,0], {'positive','descending','maximum','above_ema'}),
    ([0,0,0],[0,0,0], set()),
    ([1,np.nan,2],[0,np.nan,1], {'positive','above_ema','ema_positive'}),
    ([np.inf],[np.inf], set()),
    ([],[],set()),
])
def test_conditions(a,b,expected):
    assert {k for k,v in momentum_conditions(a,b).items() if v} == expected


def test_cross_is_not_retained():
    assert momentum_conditions([-1,1],[0,0])['cross_zero_up']
    assert not momentum_conditions([-1,1,2],[0,0,0])['cross_zero_up']


def test_prefix_causality():
    prices = [100,102,98,105,110,107,111,90,120,125]
    full = momentum_roc(prices,2)
    smooth = momentum_ema(full,3)
    for i in range(1,len(prices)+1):
        prefix = momentum_roc(prices[:i],2)
        avg = momentum_ema(prefix,3)
        np.testing.assert_allclose(prefix,full[:i])
        np.testing.assert_allclose(avg,smooth[:i])
        assert momentum_conditions(prefix,avg) == momentum_conditions(full[:i],smooth[:i])


@pytest.mark.parametrize('side,conditions', [('buy',BUY_CONDITIONS),('sell',SELL_CONDITIONS)])
def test_roles(side,conditions):
    a,b,c = conditions[:3]
    states = {a:False,b:True,c:True}
    assert evaluate_momentum_block(states,{a:'signal',b:'signal',c:'filter'},side) == (True,(b,))
    assert evaluate_momentum_block(states,{b:'filter'},side) == (False,())
    assert evaluate_momentum_block(states,{b:'signal',a:'filter'},side) == (False,())
    assert evaluate_momentum_block(states,{b:'signal',a:'off'},side) == (True,(b,))
    assert evaluate_momentum_block(states,{},side) == (False,())


def test_global_filters():
    assert evaluate_momentum_global({}, {})
    assert not evaluate_momentum_global({}, {'positive':True})
    assert evaluate_momentum_global({'positive':True}, {'positive':True,'ascending':False})
    assert not evaluate_momentum_global({'positive':True}, {'positive':True,'ascending':True})


def test_invalid_config_and_alignment():
    with pytest.raises(ValueError):
        evaluate_momentum_block({}, {'positive':'bad'}, 'buy')
    with pytest.raises(ValueError):
        evaluate_momentum_global({}, {'positive':'false'})
    with pytest.raises(ValueError):
        momentum_conditions([1],[])
