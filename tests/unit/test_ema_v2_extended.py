from types import SimpleNamespace
import pytest
from trading_engine.indicators import Filtro_EMA as E

def strategy(buy=None, sell=None, fast=(1,2,3),slow=(2,2,2),**kw):
    return SimpleNamespace(ema_config_version=2,ema_buy=buy or {},ema_sell=sell or {},ema_fast_series=list(fast),ema_slow_series=list(slow),**kw)

def buy(**kwargs):
    return kwargs

@pytest.mark.parametrize('field,fast,slow,expected',[
('fast_minimum',[3,1,2],[1,1,1],True),('fast_maximum',[1,3,2],[1,1,1],True),
('slow_minimum',[1,2,3],[3,1,2],True),('slow_maximum',[1,2,3],[1,3,2],True),
('cross_down',[3,1],[2,2],True),('cross_up',[1,3],[2,2],True),
('fast_below_slow',[1,2],[3,3],True),('fast_above_slow',[1,4],[3,3],True),
])
def test_conditions(field,fast,slow,expected):
    assert E.check_ema_buy_signal(strategy({field:True},fast=fast,slow=slow),False)[0] is expected

@pytest.mark.parametrize('name,val,fast,slow,result',[
('spread_signed_min',5,[1,11],[10,10],True),
('spread_signed_max',-5,[1,9],[10,10],True),
('spread_absolute_min',10,[1,9],[10,10],True),
('spread_absolute_max',5,[1,9],[10,10],False),
])
def test_spread(name,val,fast,slow,result):
    assert E.check_ema_buy_signal(strategy({name:{'enabled':True,'value':val}},fast=fast,slow=slow),False)[0] is result

def test_approach_and_diverge():
    x=strategy({'distance_approaching':True,'confirmation_bars':2},fast=[5,7,9],slow=[10,10,10]);assert E.check_ema_buy_signal(x,False)[0]
    x=strategy({'distance_diverging':True,'confirmation_bars':2},fast=[9,7,5],slow=[10,10,10]);assert E.check_ema_buy_signal(x,False)[0]

def test_no_lookahead():
    x=strategy({'slow_minimum':True}, fast=[2,2],slow=[3,1]); assert E.check_ema_buy_signal(x,False)==(False,None)

def test_legacy_global_veto_unchanged():
    x=SimpleNamespace(ema_slow_descendente=True,ema_slow_descendente_STATE=True)
    assert E.apply_ema_global_filter(x,True) is False

def test_v2_no_old_veto():
    x=strategy({'fast_ascending':True},ema_slow_descendente=True,ema_slow_descendente_STATE=True)
    assert E.apply_ema_global_filter(x,True) is True

def test_zero_no_signal():
    assert E.check_ema_sell_signal(strategy(sell={})) == (False,None)

def test_cross_not_pending_after_third_bar():
    x=strategy({'cross_up':True},fast=[1,3,4],slow=[2,2,2])
    assert E.check_ema_buy_signal(x,False) == (False,None)

def test_invalid_missing_data_fails_closed():
    x=strategy({'fast_ascending':True},fast=[float('nan'),2],slow=[1,2]);assert E.check_ema_buy_signal(x,False)==(False,None)

def test_other_signal_or_is_preserved():
    x=strategy({'fast_ascending':True},fast=[3,2]);assert E.check_ema_buy_signal(x,True)==(True,None)
