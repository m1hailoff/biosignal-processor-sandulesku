def main():
    from pathlib import Path
    import matplotlib.pyplot as plt
    import requests

    folder = Path(__file__).parent
    with (folder/"raw_signal.txt").open("rb") as file:
        res = requests.post("http://127.0.0.1:8000/analyze", params={"fs":250},
                            files={"file":file},timeout=30)
    res.raise_for_status()
    d = res.json()
    assert d["status"]=="success"
    assert [e["r"] for e in d["detected_events"]]==list(range(150,2500,200))
    assert abs(d["calculated_features"]["mean_qt_ms"]-429.434333)<.001
    assert abs(d["calculated_features"]["mean_qtc_ms"]-481.874281)<.001
    print(d["calculated_features"])
    fig, axes = plt.subplots(2,1,figsize=(11,6),sharex=True,layout="constrained")
    for ax,key,title in zip(axes,("raw_signal","filtered_signal"),("Исходная ЭКГ","После фильтрации")):
        y = d[key]
        ax.plot([i/d["fs"] for i in range(len(y))],y,color="#13486b",lw=1)
        for k,label,color in [("r","R","#c13c1d"),("q_onset","Начало QRS","#7753b8"),
                              ("t_end","Конец T","#098251")]:
            idx = [e[k] for e in d["detected_events"] if e[k] is not None]
            ax.scatter([i/d["fs"] for i in idx],[y[i] for i in idx],label=label,c=color,s=24,zorder=3)
        ax.set(title=title,ylabel="Амплитуда, мВ")
        ax.grid(alpha=.2)
        ax.set_ylim(top=1.65)
        ax.legend(ncol=3,loc="upper right")
    axes[-1].set_xlabel("Время, с")
    fig.savefig(folder/"ecg.png",dpi=160)
    if plt.get_backend().lower() != "agg":
        plt.show()



if __name__ == "__main__":
    main()
