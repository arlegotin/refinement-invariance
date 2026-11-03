"""Deterministic plot families derived exclusively from the saved scalar table."""
from collections import defaultdict
import os
from pathlib import Path
import tempfile
from .configuration import read_json


def export_trajectory_figures(table:Path,output:Path):
    os.environ.setdefault('MPLCONFIGDIR',str(Path(tempfile.gettempdir())/'rilo-matplotlib-cache'))
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    tables=read_json(table);output=Path(output);output.mkdir(parents=True,exist_ok=True)
    names=[]
    colors={m['method_id']:plt.get_cmap('tab20')(i) for i,m in enumerate(tables['methods'])}
    def save(fig,name):
        fig.tight_layout();fig.savefig(output/name,dpi=140,metadata={'Software':'rilo trajectory historical renderer v1'})
        plt.close(fig);names.append(name)
    def legend(ax):
        handles,labels=ax.get_legend_handles_labels()
        unique=dict(zip(labels,handles))
        if unique:ax.legend(unique.values(),unique.keys(),fontsize=8,loc='best',ncol=2 if len(unique)>8 else 1)
    def empty(ax,reason):ax.text(.5,.5,reason,ha='center',va='center',transform=ax.transAxes,wrap=True)
    runs=tables['runs'];count=max(1,len(runs))
    fig,axes=plt.subplots(count,1,figsize=(11,4.5*count),squeeze=False)
    for ax,run in zip(axes[:,0],runs):
        grouped=defaultdict(list)
        for row in run['risk_budget']:grouped[(row['method_id'],row['arm'])].append(row)
        for (method,arm),rows in grouped.items():
            x=[r['budget'] for r in rows];y=[float('nan') if r['mean'] is None else r['mean'] for r in rows]
            ax.plot(x,y,color=colors[method],linestyle='-' if arm=='rewritten' else '--',label=method+': '+arm)
            bounded=[r for r in rows if r['lower'] is not None]
            if bounded:ax.fill_between([r['budget'] for r in bounded],[r['lower'] for r in bounded],[r['upper'] for r in bounded],color=colors[method],alpha=.12)
        missing=sum(r['mean'] is None for r in run['risk_budget'])
        ax.set(title=f"{run['stage']}: {run['role']}; planned N={run['planned_n']}; incomplete points={missing}",
            xlabel='Optimizer gradient budget (last accepted model)',ylabel='Excess population risk / target signal')
        legend(ax)
    if not runs:empty(axes[0,0],'No executed trajectory stage')
    save(fig,'risk_budget.png')

    fig,axes=plt.subplots(1,2,figsize=(15,5))
    for run in runs:
        grouped=defaultdict(list)
        for row in run['twin_separation']:grouped[row['method_id']].append(row)
        for method,rows in grouped.items():
            budgets=sorted({r['budget'] for r in rows});means=[]
            for budget in budgets:
                cells=[r['frobenius'] for r in rows if r['budget']==budget]
                means.append(sum(cells)/len(cells) if len(cells)==run['planned_n']*run['planned_strata_per_suite'] else float('nan'))
            axes[0].plot(budgets,means,label=run['stage']+': '+method,color=colors[method])
    axes[0].set(xlabel='Optimizer gradient budget',ylabel='Twin-product Frobenius separation',title='Complete planned cells only; failures remain gaps')
    for receipt in tables['eta_controls']:
        grouped=defaultdict(list)
        for row in receipt['controls']:
            for family in ('single_steps','effective_time_steps'):
                for step in row['control'][family]:
                    if step['divisor'] in (1,2,4):
                        grouped[(row['method_id'],row['arm'],family,step['divisor'])].append((row['exponent'],step['linearization_error']))
        for (method,arm,family,divisor),points in grouped.items():
            points=sorted(points)
            axes[1].plot([2.**p[0] for p in points],[float('nan') if p[1] is None else p[1] for p in points],
                color=colors[method],linestyle='-' if arm=='rewritten' else '--',alpha=.65,
                marker='o' if family=='single_steps' else 'x',markersize=2,linewidth=1/divisor+.3,label=method)
    axes[1].set_yscale('symlog',linthresh=1e-16)
    axes[1].set(xscale='log',xlabel='Retained eta',ylabel='Product linearization error',title='Exact eta / eta2 / eta4; solid R / dashed U\no: single steps; x: fixed time; no sampling bands')
    if not tables['eta_controls']:empty(axes[1],tables['controls_reason'])
    for ax in axes:legend(ax)
    save(fig,'twin_eta.png')

    fig,ax=plt.subplots(figsize=(12,5))
    positions=[];labels=[];i=0
    for run in runs:
        for row in run['stratum_effects']:
            label=run['stage']+': '+row['case_id'];positions.append(i);labels.append(label)
            if row['mean'] is not None:
                ax.plot(i,row['mean'],'o',color='tab:blue')
                if row['lower'] is not None:ax.vlines(i,row['lower'],row['upper'],color='tab:blue')
            else:ax.text(i,0,'incomplete',rotation=90,va='bottom',fontsize=8)
            i+=1
    ax.axhline(0,color='black',linewidth=.7)
    ax.set_xticks(positions,labels,rotation=70,ha='right',fontsize=8)
    ax.set(ylabel='C: right minus GD rewritten normalized risk AUC',title='Per-stratum descriptive effects; 95% whole-suite intervals, no clipping')
    if not positions:empty(ax,'No per-stratum observations')
    save(fig,'stratum_effects.png')

    fig,axes=plt.subplots(1,3,figsize=(18,5))
    for run in runs:
        grouped=defaultdict(list)
        for row in run['curves']:grouped[(row['suite_id'],row['case_id'],row['method_id'],row['arm'])].append(row)
        for (_,_,method,arm),rows in grouped.items():
            rows=sorted(rows,key=lambda r:r['budget'])
            axes[0].plot([r['elapsed_ns']/1e9 for r in rows],[float('nan') if r['total_risk'] is None else r['total_risk'] for r in rows],
                color=colors[method],linestyle='-' if arm=='rewritten' else '--',alpha=.5,label=method+': '+arm)
        for row in run['rows']:
            method=row['method_id'];summary=row['summary'];terminal=row['terminal']
            if row['kind']=='direct':
                if terminal['metrics'] is not None and terminal['solver_metadata'] is not None:
                    seconds=terminal['solver_metadata']['timing_ns']['objective_trial']/1e9
                    risk=terminal['metrics']['total_risk']
                    for ax in axes[:2]:ax.scatter(seconds,risk,marker='*',s=70,color=colors[method],label=method+' one-shot')
                continue
            for arm,value in summary['arms'].items():
                cost=terminal['arms'][arm]['cost']['elapsed_ns']/1e9;risk=value['final_total_risk']
                if risk is not None:axes[1].scatter(cost,risk,color=colors[method],marker='x' if terminal['status']=='failure' else 'o',alpha=.6,label=method)
                for target in value['time_to_target'].get('risk',[]):
                    seconds=cost if target['right_censored'] else target['elapsed_ns']/1e9
                    axes[2].scatter(seconds,target['threshold'],marker='>' if target['right_censored'] else 'o',color=colors[method],alpha=.5,label='right-censored' if target['right_censored'] else 'attained')
    axes[0].set(xlabel='Retained optimizer seconds (including recovery)',ylabel='Total population risk',title='Accepted risk / measured time; stars: one-shot solves')
    axes[1].set(xlabel='Retained optimizer / solver seconds',ylabel='Final total population risk',title=f"Cost frontier; failed rows={len(tables['failures'])}; x = failed")
    axes[2].set(xlabel='Observed seconds; > marks nonattainment',ylabel='Population-risk target',title='Risk targets: attained or right-censored')
    for ax in axes:legend(ax)
    if not runs:empty(axes[0],'No executed trajectory stage')
    save(fig,'time_risk_cost.png')
    return names
