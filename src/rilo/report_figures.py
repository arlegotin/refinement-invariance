"""Static scientific figures consume the saved scalar table exclusively."""
import os
from pathlib import Path
import tempfile

from .configuration import read_json


def export_figures(table:Path,output:Path):
    # Never rely on a writable home directory or implicit GUI backend.
    cache=Path(tempfile.gettempdir())/'rilo-matplotlib-cache';cache.mkdir(exist_ok=True)
    os.environ.setdefault('MPLCONFIGDIR',str(cache))
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    tables=read_json(table);output=Path(output);output.mkdir(parents=True,exist_ok=True)
    names=[]
    def save(fig,name):
        fig.tight_layout();fig.savefig(output/f'{name}.png',dpi=160,metadata={'Software':'rilo artifact-driven report'});plt.close(fig);names.append(name+'.png')
    fig,ax=plt.subplots(figsize=(7,4.5))
    for family in ('gd','left','right','symmetric'):
        rows=[r for r in tables['deterministic']['shear'] if r['rule']==family]
        ax.plot([r['kappa'] for r in rows],[r['exact'] for r in rows],label=family)
        ax.scatter([r['kappa'] for r in rows],[r['measured'] for r in rows],s=12)
    ax.set(xscale='log',xlabel='kappa',ylabel='maximum absolute insertion defect',title='Exact two-insertion shear witness (unit gain)');ax.legend();save(fig,'shear')
    fig,ax=plt.subplots(figsize=(7,4.5))
    for n in (2,3,5,10):
        rows=[r for r in tables['deterministic']['cycles'] if r['n']==n]
        ax.plot([r['epsilon'] for r in rows],[r['analytic_log10'] for r in rows],label=f'n={n}, slope={2*n}')
        measured=[r for r in rows if not r['underflow']]
        ax.scatter([r['epsilon'] for r in measured],[r['measured_log10'] for r in measured],s=12)
        lost=[r for r in rows if r['underflow']]
        ax.scatter([r['epsilon'] for r in lost],[r['analytic_log10'] for r in lost],marker='x',s=35,color='black')
    ax.set(xscale='log',xlabel='epsilon (log scale)',ylabel='log10 dissipation (analytic logarithm)',title='Cycle dissipation; x marks measured float64 underflow');ax.legend();save(fig,'cycles')
    fig,axes=plt.subplots(2,5,figsize=(18,7),sharey=True)
    families=('dense','symmetric','skew','trace','nilpotent_rank_one')
    selected=[r for r in tables['runs'] if r['phase']=='frontier'] or tables['runs']
    any_rows=False
    for column,family in enumerate(families):
        for run in selected:
            by_method={}
            for row in run['per_stratum']:
                if row['stratum']['gradient_family']!=family:continue
                any_rows=True;by_method.setdefault(row['method_id'],[]).append(row)
            for method,rows in by_method.items():
                for regime in sorted({r['stratum']['regime'] for r in rows}):
                    for axis_index,(condition,label) in enumerate((('factor_condition_mean','max realized factor condition'),('product_condition_mean','realized product condition'))):
                        axis=axes[axis_index,column]
                        values=[r for r in rows if r['stratum']['regime']==regime and r['residual']['mean'] is not None and r[condition] is not None]
                        x=[r[condition] for r in values];y=[r['residual']['mean'] for r in values]
                        axis.scatter(x,y,s=12,label=f"{run['role']}:{method}:{regime}",alpha=.65,
                                     marker='o' if regime=='independent_factors' else '^')
                        for a,b,r in zip(x,y,values):
                            if r['residual']['lower'] is not None:axis.vlines(a,r['residual']['lower'],r['residual']['upper'],alpha=.3)
                        axis.set(xscale='log',xlabel=label,title=family)
        for axis in axes[:,column]:axis.set_xscale('log')
    axes[0,0].set_ylabel('general rewrite discrepancy (suite means)')
    axes[1,0].set_ylabel('general rewrite discrepancy (suite means)')
    if not any_rows:axes[0,2].text(.5,.5,'No sampled evidence',transform=axes[0,2].transAxes,ha='center')
    else:axes[0,-1].legend(fontsize=4,loc='upper left',bbox_to_anchor=(1,1))
    fig.suptitle('Descriptive per-stratum effects; circles=factor regime, triangles=product/split regime; unadjusted suite intervals');save(fig,'condition')
    fig,axes=plt.subplots(1,2,figsize=(10,4.5))
    for run in selected:
        for row in run['tradeoff']:
            residual=row['residual']['mean'];cosine=row['descent_cosine']['mean'];runtime=row['update_pair_ns']['mean']
            if residual is None or runtime is None or cosine is None:continue
            contextual=row['method_id'] in ('dense_flow','one_metric_factor','one_metric_gram')
            label=f"{run['role']}:{row['method_id']}"+(' (context)' if contextual else '')
            for ax,x in ((axes[0],cosine),(axes[1],runtime)):
                ax.scatter(x,residual,marker='s' if contextual else 'o',label=label,s=28)
                interval=row['residual']
                if interval['lower'] is not None:ax.vlines(x,interval['lower'],interval['upper'],alpha=.5)
    axes[0].set(xlabel='split descent cosine',ylabel='general rewrite discrepancy')
    axes[1].set(xlabel='parent + split update ns (setup excluded)',xscale='log')
    handles,labels=axes[1].get_legend_handles_labels()
    if handles:axes[1].legend(fontsize=6,loc='upper left',bbox_to_anchor=(1,1))
    else:axes[0].text(.5,.5,'No matched sampled evidence',transform=axes[0].transAxes,ha='center')
    fig.suptitle('Descriptive frontier; contextual information and setup differ');save(fig,'tradeoff')
    return names
