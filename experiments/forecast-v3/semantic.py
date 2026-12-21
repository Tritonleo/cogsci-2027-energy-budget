"""Plan a risk-versus-number contrast. No stored LLM outputs are used."""
import sys
import numpy as np
from models import P, participants, SEED
from validate import save_csv
from diagnostics import J, generators, metrics
from design import V

H=np.eye(4)-np.ones((4,4))/4-np.outer(P-50,P-50)/np.sum((P-50)**2)


def comparison(risk,number,ref):
    """One full paired block of 32 x 2 forecasts. Project after removing mean and slope."""
    h=H@ref
    if h@h<1e-8: raise ValueError('No human nonlinear component')
    def average(q):
        return q.reshape(*q.shape[:-1],8,4).mean(-2)
    d=average(risk-number)
    u=metrics(risk)-metrics(number)
    return np.stack([u[...,:2].mean(-1),d@h/(h@h),u[...,4]],axis=-1)


def run(y):
    # The reference is fixed for the prospective contrasts, not an answer key for synthetic data.
    people=y.mean((1,3))
    h=people.mean(0)
    samples=people[np.random.default_rng(SEED).integers(0,27,(10000,27))].mean(1)
    w=np.array([2.,-3,1,0])/np.sqrt(14)
    cap=np.minimum(P,60)
    # Saturated four-point basis. An exactly equivalent rival for any shape.
    basis=np.column_stack([np.ones(4),P-50,(P>50).astype(float),cap-50])
    assert np.linalg.matrix_rank(basis)==4
    np.testing.assert_allclose(w@basis[:,[0,1,3]],0,atol=1e-12)
    coef=np.linalg.solve(basis,h)
    save_csv('equivalence.csv',[dict(p=p,observed=val,fitted=pred,
              intercept=coef[0],linear=coef[1],step=coef[2],cap=coef[3])
              for p,val,pred in zip(P,h,basis@coef,strict=True)])
    labels=['30','40','60','70','axis1','axis2','beyond_cap']
    X=np.vstack([H,V/np.linalg.norm(V,axis=1,keepdims=True),w])
    ci=np.quantile(samples@X.T,[.025,.975],axis=0)
    save_csv('human_shape.csv',[dict(component=k,pp=m,lo=a,hi=b)
              for k,m,a,b in zip(labels,X@h,*ci,strict=True)])
    gen=generators()
    num=gen['shift']
    # Thought experiments differ only in how risk semantics changes the nonlinear response.
    rows=[]
    alternatives={'same_transfer':num,'less_shape':.5*(num+gen['line']),
                  'partial_pull':.5*(num+gen['line']+(H@h)[J]),
                  'more_level_only':num+4,'risk_cap60':gen['cap60']}
    for key,q in alternatives.items():
        u,a,b=comparison(q,num,h)
        rows.append(dict(scenario=key,delta_U=u,attraction=a,delta_B=b))
    np.testing.assert_allclose(comparison(alternatives['partial_pull'],num,h),[-.5,.5,0],atol=1e-10)
    save_csv('semantic_scenarios.csv',rows)


if __name__=='__main__':
    if not __debug__: raise SystemExit('Run without -O')
    run(participants(sys.argv[1]))
