"""Обработка одного отведения ЭКГ без сетевых зависимостей."""
import math as m
from statistics import median, fmean, pstdev

import numpy as np
from scipy.signal import cheb2ord, cheby2, sosfiltfilt

import config as c


def sections(fs):
    """Рассчитать границы задерживания по заданной полосе пропускания."""
    if not 2*c.PASS_HZ[1] < fs <= c.MAX_FS:
        raise ValueError("Недопустимая частота дискретизации")
    upper = min(c.STOP_HZ[1], (fs/2 + c.PASS_HZ[1])/2)
    order, wn = cheb2ord(c.PASS_HZ, (c.STOP_HZ[0], upper),
                         c.PASS_LOSS_DB, c.RS_DB, fs=fs)
    return cheby2(order, c.RS_DB, wn, btype="bandpass", fs=fs, output="sos")


def filter_signal(raw_data, fs):
    sos = sections(fs)
    x = np.asarray(raw_data, dtype=float)
    if x.ndim != 1 or len(x) < c.MIN_DURATION*fs or not np.isfinite(x).all():
        raise ValueError("Нужны конечные числа и не менее 2 секунд ЭКГ")
    if np.ptp(x) == 0:
        return [0.] * len(x)
    return sosfiltfilt(sos, x, padlen=round(c.PAD_SECONDS*fs)).tolist()


def detect_events(filtered_data, fs):
    x = filtered_data
    mid = median(x)
    height = max(x)-mid
    if height <= 0:
        return []
    peaks = []
    for i in range(1, len(x)-1):
        if x[i] < mid+c.R_THRESHOLD*height or not x[i-1]<x[i]>=x[i+1]:
            continue
        if peaks and i-peaks[-1] < c.REFRACTORY*fs:
            if x[i]>x[peaks[-1]]:
                peaks[-1] = i
        else:
            peaks.append(i)
    events = []
    h = max(1, round(fs*c.SLOPE_RADIUS))
    for j,r in enumerate(peaks):
        def at(seconds):
            return r+round(seconds*fs)
        e = dict(r=r, q_onset=None, t_peak=None, t_end=None, qt_ms=None,
                 rr_s=(r-peaks[j-1])/fs if j else None, qtc_ms=None)
        events.append(e)
        left,right = map(at,c.BASE_WINDOW)
        if left<0:
            continue
        base = median(x[left:right])
        amp = x[r]-base
        if amp <= 0:
            continue
        q0,q1 = map(at,c.Q_WINDOW)
        q = min(range(q0,q1), key=x.__getitem__)
        if x[q] < base-c.Q_THRESHOLD*amp:
            e['q_onset'] = next((i for i in range(q-1,q0-1,-1)
                                 if x[i]>=base-c.Q_THRESHOLD*amp),None)
        end = min(len(x)-1,at(c.T_LIMIT))
        if j+1<len(peaks):
            end = min(end,peaks[j+1]-round(fs*c.NEXT_GUARD))
        start,stop = map(at,c.T_WINDOW)
        stop = min(stop,end-h)
        if stop<=start+h:
            continue
        peak = max(range(start,stop),key=x.__getitem__)
        if x[peak]-base < c.T_MIN*amp or peak in (start,stop-1):
            continue
        e['t_peak'] = peak
        def slope(i):
            return (x[i+h]-x[i-h])/(2*h)
        k = min(range(peak+h,end-h+1),key=slope)
        if slope(k)>=0:
            continue
        hit = k+(base-x[k])/slope(k)
        if not k<hit<=min(end,k+c.MAX_EXTRAPOLATION*fs):
            continue
        e.update(t_end=round(hit), t_end_exact=hit, tangent_index=k, baseline=base, slope=slope(k))
        if e['q_onset'] is not None:
            e['qt_ms'] = 1000*(hit-e['q_onset'])/fs
            if j:
                e['qtc_ms'] = e['qt_ms']/m.sqrt(e['rr_s'])
    return events


def extract_features(filtered_data, event_indices, fs):
    def avg(key):
        values = [e[key] for e in event_indices if e[key] is not None]
        return fmean(values) if values else None
    return dict(mean_amplitude=fmean(filtered_data),std_amplitude=pstdev(filtered_data),
                r_count=len(event_indices),
                qt_count=sum(e["qt_ms"] is not None for e in event_indices),
                qtc_count=sum(e["qtc_ms"] is not None for e in event_indices),
                mean_qt_ms=avg('qt_ms'),mean_qtc_ms=avg('qtc_ms'))


def process_biosignal(raw_signal_list, fs=c.DEFAULT_FS):
    y = filter_signal(raw_signal_list,fs)
    events = detect_events(y,fs)
    return dict(raw_signal=list(raw_signal_list),filtered_signal=y,detected_events=events,
                calculated_features=extract_features(y,events,fs))

