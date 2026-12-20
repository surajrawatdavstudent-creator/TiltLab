"""Run benchmark, export synthetic samples, figures, and an offline report."""
import argparse
import base64
import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from tiltlab import simulate, estimate, metrics, SCENARIOS, METHODS, CAL, BASE_GAIN
BASE = Path(__file__).resolve().parent
COLORS = ["#9d7237", "#788398", "#3779ad", "#237a65"]
LABELS = ["Clean", "Linear acceleration", "Accelerometer dropout", "Norm-preserving error", "Mixed conditions"]

def export(seed_count, first_seed, directory):
    directory.mkdir(parents=True, exist_ok=True)
    rows = []
    for scenario in SCENARIOS:
        for seed in range(first_seed, first_seed+seed_count):
            tr = simulate(seed, scenario)
            estimates, _ = estimate(tr)
            for method, values in metrics(tr, estimates).items():
                rows.append(dict(scenario=scenario, seed=seed, method=method, **values))
    with (directory/"trials.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    summary = []
    for scenario in SCENARIOS:
        for method in METHODS:
            group = [r for r in rows if r["method"] == method and r["scenario"] == scenario]
            rmse = np.array([r["rmse_deg"] for r in group])
            faults = [r["fault_rmse_deg"] for r in group if r["fault_rmse_deg"] is not None]
            summary.append(dict(scenario=scenario, method=method, mean_rmse_deg=rmse.mean(),
                std_rmse_deg=rmse.std(ddof=1) if len(rmse)>1 else 0, mean_peak_deg=np.mean([r["peak_deg"] for r in group]),
                mean_fault_rmse_deg=np.mean(faults) if faults else None))
    with (directory/"summary.csv").open("w", newline="") as f:
        w=csv.DictWriter(f, fieldnames=list(summary[0])); w.writeheader(); w.writerows(summary)
    tr = simulate(first_seed, "mixed")
    values, gain = estimate(tr)
    with (directory/"mixed_example.csv").open("w",newline="") as f:
        w=csv.writer(f); w.writerow(["time_s","truth_deg","gyro_deg_s","accel_x_g","accel_z_g","fault_label",*METHODS,"adaptive_gain"])
        w.writerows(zip(tr.t,tr.truth,tr.gyro,*tr.accel.T,tr.fault.astype(int),*(values[x] for x in METHODS),gain))
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,"axes.spines.right":False,
        "axes.labelcolor":"#26364b","xtick.color":"#46576b","ytick.color":"#46576b","axes.edgecolor":"#b8c3cf"})
    fig,ax=plt.subplots(figsize=(11,5.2),layout="constrained")
    y = np.arange(len(SCENARIOS))
    for i,m in enumerate(METHODS):
        group=[r for r in summary if r["method"]==m]
        ax.barh(y+(i-1.5)*.18,[r["mean_rmse_deg"] for r in group],height=.16,label=m,color=COLORS[i],
            xerr=[r["std_rmse_deg"] for r in group],error_kw={"elinewidth":.7,"capsize":2,"alpha":.6})
    ax.set_yticks(y, LABELS); ax.invert_yaxis(); ax.set_xlabel("Mean trial RMSE (degrees) · lower is better")
    ax.set_title(f"Performance across {seed_count} random seeds per scenario",loc="left",fontweight="bold",pad=14)
    ax.legend(loc="upper center",bbox_to_anchor=(0.5,-0.16),frameon=False,ncol=4); ax.xaxis.grid(alpha=.16);ax.set_axisbelow(True)
    fig.savefig(directory/"benchmark.png",dpi=160,facecolor="white");plt.close(fig)
    fig,(ax,bx)=plt.subplots(2,1,sharex=True,figsize=(11,6.6),height_ratios=(2.6,1),layout="constrained")
    ax.plot(tr.t[CAL:],tr.truth[CAL:],color="#142238",lw=2.3,label="True angle")
    for i,m in enumerate(METHODS[2:],2): ax.plot(tr.t[CAL:],values[m][CAL:],color=COLORS[i],lw=1.5,label=m)
    for p in (ax,bx):
        p.fill_between(tr.t,0,1,where=tr.fault,transform=p.get_xaxis_transform(),color="#e8b77a",alpha=.22,linewidth=0)
        p.grid(alpha=.16)
    ax.set_ylabel("Tilt (degrees)");ax.legend(ncol=3,frameon=False,loc="upper right")
    ax.set_title(f"Mixed-condition example · seed {first_seed}",loc="left",fontweight="bold")
    bx.plot(tr.t,gain/BASE_GAIN,color=COLORS[-1]);bx.set_ylabel("Relative gain")
    bx.set_xlabel("Time (seconds)");bx.set_ylim(-.03,1.1);bx.set_xlim(CAL*.01,30)
    fig.savefig(directory/"trace.png",dpi=160,facecolor="white");plt.close(fig)
    return summary

def make_report(summary, directory, count, seed):
    def data(s,m): return next(r for r in summary if r["scenario"]==s and r["method"]==m)
    fixed=data("mixed","Fixed gain")["mean_rmse_deg"]; adaptive=data("mixed","Adaptive gain")["mean_rmse_deg"]
    reduction=100*(fixed-adaptive)/fixed
    best=min(METHODS,key=lambda m:data("mixed",m)["mean_rmse_deg"])
    change=("lower" if reduction>=0 else "higher")
    def img(name):
        return "data:image/png;base64,"+base64.b64encode((directory/name).read_bytes()).decode()
    table=""
    for s,label in zip(SCENARIOS,LABELS):
        table+="<tr><th scope='row'>"+label+"</th>"+ "".join(f"<td>{data(s,m)['mean_rmse_deg']:.2f}</td>" for m in METHODS)+"</tr>"
    html=f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>TiltLab | Sensor fusion experiment</title>
<style>
:root{{--ink:#182b3e;--muted:#576b7e;--line:#d9e1e8;--paper:#fff;--accent:#16634f}}
*{{box-sizing:border-box}}body{{margin:0;background:#eef2f5;color:var(--ink);font:15px/1.6 system-ui,sans-serif}}
main{{max-width:1100px;margin:auto;background:var(--paper);padding:clamp(20px,5vw,58px)}}header{{border-top:5px solid var(--accent);padding:24px 0 18px;border-bottom:1px solid var(--line)}}small,.muted{{color:var(--muted)}}h1{{font-size:clamp(34px,5.2vw,60px);margin:0;letter-spacing:-.045em;line-height:1.1}}h2{{font-size:24px;margin-top:38px;line-height:1.25}}h3{{margin-bottom:4px}}p{{max-width:80ch}}.lead{{font-size:18px;color:var(--muted);max-width:65ch}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin:24px 0}}.stat{{border:1px solid var(--line);padding:16px;border-radius:8px}}.stat strong{{font-size:28px;display:block;color:var(--accent);font-variant-numeric:tabular-nums}}figure{{margin:16px 0;border:1px solid var(--line);border-radius:8px;overflow:hidden}}figure img{{width:100%;display:block}}figcaption{{font-size:13px;padding:10px 15px;color:var(--muted)}}.scroll{{overflow:auto}}table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;min-width:535px}}td,th{{padding:12px;border-bottom:1px solid var(--line);text-align:right}}th:first-child{{text-align:left}}thead{{background:#edf3f2}}code{{background:#edf3f2;padding:2px 5px;border-radius:4px}}.note{{border-left:4px solid #ba8b4a;padding:10px 14px;background:#faf6ef}}a{{color:#16634f}}footer{{border-top:1px solid var(--line);margin-top:24px;padding-top:18px;color:var(--muted);font-size:13px}}@media print{{body{{background:white}}main{{padding:12px}}figure,.grid,table{{break-inside:avoid}}}}
</style><main><header><small>ENGINEERING EXPERIMENT · SINGLE-AXIS IMU · SYNTHETIC DATA</small><h1>TiltLab</h1><p class="lead">Can an orientation estimator avoid trusting an accelerometer when the sensor is disturbed?</p><p>Reproducible simulation benchmark · 100 Hz sampling · {count} seeds per scenario</p></header>
<div class="grid"><div class="stat"><small>Mixed / fixed RMSE</small><strong>{fixed:.2f}°</strong></div><div class="stat"><small>Mixed / adaptive RMSE</small><strong>{adaptive:.2f}°</strong></div><div class="stat"><small>Adaptive vs. fixed</small><strong>{abs(reduction):.1f}%</strong>{change} mean RMSE</div><div class="stat"><small>Scenario–seed combinations</small><strong>{count*len(SCENARIOS)}</strong></div></div>
<h2>Question and design</h2><p>A gyroscope measures angular velocity but integration accumulates bias. An accelerometer can estimate tilt relative to gravity, but motion introduces additional acceleration. This experiment compares four causal estimators with access to the same simulated measurements. The hypothesis is that reducing accelerometer correction when magnitude or angle disagreement is large improves robustness during motion.</p>
<h2>Method</h2><p>At each sample, the prediction is the previous estimate plus the calibrated angular velocity times the time step. The fixed filter adds a constant fraction of the accelerometer–prediction difference. The adaptive filter multiplies that fraction by two confidence terms: closeness to 1 g and agreement with the predicted angle. Both filters use only the gyro when the accelerometer is missing. A 1.5 s stationary initialization period is excluded from scoring.</p><p>The model tests five predefined conditions, including a constructed norm-preserving disturbance that challenges magnitude-only gating. Angle truth and disturbance labels are used for evaluation, not estimation. Seeds {seed}–{seed+count-1}; base gain {BASE_GAIN:.5f}; 30 s per trial. No physical sensor measurements are claimed.</p>
<h2>Benchmark</h2><figure><img src="{img('benchmark.png')}" alt="Horizontal bar chart of mean RMSE for four methods across five scenarios"><figcaption>Bars show mean per-trial root mean square error; error bars show one sample standard deviation across seeds (not confidence intervals).</figcaption></figure>
<div class="scroll"><table><thead><tr><th>Scenario / RMSE (°)</th>{''.join('<th>'+m+'</th>' for m in METHODS)}</tr></thead><tbody>{table}</tbody></table></div>
<h2>Why the gain changes</h2><figure><img src="{img('trace.png')}" alt="Mixed-condition angle trajectories and relative adaptive gain over time"><figcaption>Shaded intervals mark injected faults. The adaptive gain falls during disagreement or unavailable readings; it rises as input consistency returns.</figcaption></figure>
<h2>Interpretation</h2><p>In the mixed condition, {best.lower()} had the lowest mean RMSE among the four estimators. The adaptive filter's mean RMSE was {abs(reduction):.1f}% {change} than the fixed-gain baseline. The gyro-only baseline is particularly competitive in the mixed scenario because residual bias is small and each trial lasts only 30 seconds. This result is specific to the simulated trajectory and chosen sensor errors; it does not establish that adaptive fusion outperforms all alternatives. Check individual scenarios in the table for trade-offs.</p>
<div class="note"><strong>Limitations.</strong> Single-axis model, a single family of motion trajectories, ideal sampling, synthetic noise, fixed heuristics, and no hardware validation. A low-confidence accelerometer is not necessarily faulty. Long disturbances can cause gyro drift; norm-preserving errors may evade magnitude checks. This is an educational benchmark, not a safety-critical device or a novel published algorithm.</div>
<h2>Reproduce or extend</h2><p>Run <code>python run_experiment.py</code> and <code>python -m unittest discover -s tests</code>. The archive contains per-run CSV measurements, source code, tests, and a suggested independent follow-up. Try changing bias drift or the confidence thresholds and report whether the result changes.</p>
<h2>Technical background</h2><ul><li><a href="https://www.analog.com/en/resources/app-notes/an-1057.html">Analog Devices, AN-1057: Using an Accelerometer for Inclination Sensing</a></li><li><a href="https://ahrs.readthedocs.io/en/latest/filters/complementary.html">AHRS documentation: Complementary Filter</a></li></ul>
<footer>AI-assisted initial implementation and synthetic experiments; designed as a reproducible learning project. A student should describe their own subsequent changes and verification separately.</footer></main></html>"""
    (directory/"TiltLab_Report.html").write_text(html,encoding="utf-8")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--seeds",type=int,default=20);parser.add_argument("--first-seed",type=int,default=100);parser.add_argument("--output",type=Path,default=BASE/"results")
    args=parser.parse_args()
    if not 1<=args.seeds<=500: parser.error("--seeds must be 1–500")
    summary=export(args.seeds,args.first_seed,args.output)
    make_report(summary,args.output,args.seeds,args.first_seed)
    print(f"Saved {len(SCENARIOS)*args.seeds*len(METHODS)} method-run results in {args.output}")
    for r in summary:
        print(f"{r['scenario']:18s} {r['method']:14s} {r['mean_rmse_deg']:6.2f}°")
