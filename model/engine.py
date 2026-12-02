"""팀 v4c 시뮬레이션 엔진 이식.

원본(시뮬레이션_v4_jeju.py)의 계산 함수를 연산 순서까지 그대로 옮겼다(같은 입력·시드면 같은 숫자).
모듈 전역 상수 대신 Model(inputs)가 파생 배열을 만든다. ②·v3 조합·B안 원안·결정적 스트레스·엑셀 출력은 옮기지 않았다.
금액: 내부는 원, 결과는 억원. 가격: $/bbl. 월 인덱스: 0..NH-1 = 2026-07..12, NH.. = 2027-01..2028-03.
"""
from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass
from typing import Literal

import numpy as np

from model.inputs import Inputs

NF = 15  # 2027-01..2028-03


def stage(p, spec):
    start, step, mx = spec
    c = np.asarray(p) * 100.0 / 42.0
    return np.clip(np.floor((c - start) / step) + 1, 0, mx)


def ncdf(x):
    return 0.5 * (1.0 + np.vectorize(math.erf)(np.asarray(x, dtype=float) / math.sqrt(2.0)))


def black76(F, K, sigma, T, r, put=False):
    F = np.asarray(F, dtype=float); K = np.asarray(K, dtype=float)
    sT = sigma * math.sqrt(T)
    d1 = (np.log(F / K) + 0.5 * sigma ** 2 * T) / sT
    c = math.exp(-r * T) * (F * ncdf(d1) - K * ncdf(d1 - sT))
    return c - math.exp(-r * T) * (F - K) if put else c


def sigma_eff(sigma, T_start, T):
    return sigma * math.sqrt((T_start + (1 / 12) / 3) / T)


def month_start(idx):
    y, m = (2027, idx + 1) if idx < 12 else (2028, idx - 11)
    return dt.date(y, m, 1)


@dataclass(frozen=True)
class Strategy:
    id: str
    kind: Literal["none", "gap"]
    alpha: float = 0.0
    put: bool = False
    r1: float = 0.0             # ① $197.4 콜 비율
    premium_krw: float = 0.0    # 체결 시 선지급(원), 첫 달에 더함


class Model:
    def __init__(self, inp: Inputs):
        self.inp = inp
        self.D = inp.days
        self.NH = len(inp.hist_2026)
        self.NM = self.NH + NF
        self.FX0 = inp.FX
        self.W = np.array(inp.weights)
        self.FWD = np.array(list(inp.fwd))
        self.MONTH_LEVEL = np.concatenate([np.array(inp.hist_2026), self.FWD])
        self.CAL = [f"2026-{m:02d}" for m in range(13 - self.NH, 13)] + [f"2027-{m:02d}" for m in range(1, 13)] + ["2028-01", "2028-02", "2028-03"]
        self.FUEL_CAL = self.CAL[self.NH + 1:self.NH + 13]
        self.Q_SHARE_M = np.array([inp.q_share[(int(c[5:7]) - 1) // 3] / 3.0 for c in self.FUEL_CAL])
        self.N1_M = inp.N1 * 1e6 * self.Q_SHARE_M
        self.CONS_M = inp.V_year * 1e6 * self.Q_SHARE_M
        self.JEJU_TBL = self._interp_table()
        self.REV_I_USD = (self.JEJU_TBL * np.array(inp.pax_zone)[None, :]).sum(axis=1) * (1 - inp.eps) / 12.0
        self.RPS_D_KRW = inp.pax_dom * inp.dom_krw_per_stage_net * (1 - inp.eps) / 12.0
        self.Q_OBS = self._gap_quantities(inp.gap.q_peak, inp.gap.q_base)
        self.Q_PUT_OBS = self._gap_quantities(inp.gap.q_put_peak, inp.gap.q_put_base)

    # ---- 표·수량 ----
    def _interp_table(self):
        known = self.inp.jeju_table_known
        kn = sorted(known); tbl = np.zeros((34, 6))
        for z in range(6):
            pts = [(0, 0.0)] + [(k, float(known[k][z])) for k in kn if known[k][z] is not None]
            xs, ys = zip(*pts); tbl[:, z] = np.interp(np.arange(34), xs, ys)
        return tbl

    def _gap_quantities(self, peak, base):
        """관찰월(2027-01..11) 기준 수량(bbl). 탑승월 = 관찰월 + 1."""
        q = np.zeros(12)
        for obs in range(11):
            bm = obs + 2
            q[obs] = peak if bm in self.inp.gap.peak_months else base
        return q

    # ---- 경로 ----
    def simulate_paths(self, n, sigma, seed, jump=None):
        D, NH = self.D, self.NH
        rng = np.random.default_rng(seed)
        steps = NF * D; dtd = 1.0 / (12 * D)
        z = rng.standard_normal((n, steps))
        logx = np.cumsum(-0.5 * sigma ** 2 * dtd + sigma * math.sqrt(dtd) * z, axis=1)
        if jump:
            lam, mu, sd, hl = jump["lam"], jump["mean_log"], jump["sd_log"], jump["half_life_m"]
            decay = 0.5 ** (1.0 / (hl * D))
            occur = rng.random((n, steps)) < lam * dtd
            size = rng.normal(mu, sd, (n, steps)) * occur
            level = np.zeros(n); shock = np.empty((n, steps))
            for t in range(steps):
                level = level * decay + size[:, t]; shock[:, t] = level
            logx = logx + shock
        fut = (self.FWD.repeat(D)[None, :] * np.exp(logx)).reshape(n, NF, D)
        hist = np.broadcast_to(np.array(self.inp.hist_2026)[None, :, None], (n, NH, D))
        return np.concatenate([hist, fut], axis=1)

    def path_from_monthly(self, levels):
        return np.broadcast_to(np.asarray(levels, dtype=float)[None, :, None], (1, self.NM, self.D)).copy()

    # ---- 할증료·연료비 ----
    def stages_from_paths(self, paths):
        n = paths.shape[0]; half = self.D // 2
        st_i = np.zeros((n, self.NM)); st_d = np.zeros((n, self.NM))
        for j in range(2, self.NM):
            win = np.concatenate([paths[:, j - 2, half:], paths[:, j - 1, :half]], axis=1)
            st_i[:, j] = stage(win.mean(axis=1), self.inp.intl)
            st_d[:, j] = stage(paths[:, j - 2, :].mean(axis=1), self.inp.dom)
        return st_i.astype(int), st_d

    def surcharge_rev_krw(self, paths, fx, dm_i, dm_d):
        """(n, 12) 급유(탑승)월 2027-02..2028-01 할증료 회수(원), 발권 코호트 가중."""
        n = paths.shape[0]; NH = self.NH
        st_i, st_d = self.stages_from_paths(paths)
        rev = np.zeros((n, 12))
        for m in range(12):
            col = NH + 1 + m
            for k, w in enumerate(self.W):
                rev[:, m] += w * (self.REV_I_USD[st_i[:, col - k]] * fx[col] * dm_i[col] + self.RPS_D_KRW * st_d[:, col - k] * dm_d[col])
        return rev

    def fuel_cost_krw(self, pavg, fx, dm_i, dm_d):
        """급유월 t의 연료비(원) = 월 소비 × 전월 가격(관찰월) × FX(급유월)."""
        NH = self.NH
        dm_fuel = 0.875 * dm_i + 0.125 * dm_d
        return self.CONS_M[None, :] * pavg[:, NH:NH + 12] * fx[NH + 1:NH + 13] * dm_fuel[NH + 1:NH + 13]

    def budget(self):
        base = self.path_from_monthly(self.MONTH_LEVEL)
        bavg = base.mean(axis=2); one = np.ones(self.NM); fx0 = np.full(self.NM, self.FX0)
        return (self.fuel_cost_krw(bavg, fx0, one, one) - self.surcharge_rev_krw(base, fx0, one, one))[0]

    # ---- 갭 커버(A안·B안) ----
    def fixed_strikes(self, alpha):
        """체결일 선도로 정한 탑승월별 고정 K1·K2(원/bbl), 관찰월 인덱스 0..10."""
        lv = self.MONTH_LEVEL; NH = self.NH
        b = {}
        for j in range(2, self.NM):
            b[j] = 0.5 * (lv[j - 2] + lv[j - 1])
        for k, v in self.inp.basis_known.items():
            b[self.CAL.index(k)] = v
        g = self.inp.gap; K1 = np.zeros(12); K2 = np.zeros(12); base = np.zeros(12)
        for obs in range(11):
            bm_idx = NH + obs + 1
            bl = sum(w * b[bm_idx - k] for w, k in zip(g.w_basis, (1, 2, 3))) * self.FX0
            base[obs] = bl
            K1[obs] = min(alpha * bl, g.safe_krw); K2[obs] = K1[obs] + g.width_krw
            if g.k2_cap_safe: K2[obs] = min(K2[obs], g.safe_krw)
        return K1, K2, base

    def gap_premium(self, alpha, sig_call, sig_put):
        """A안 콜스프레드 프리미엄과 B안 풋스프레드 수취(억원), 체결일 Black-76(행사가는 FX0로 USD 환산)."""
        K1, K2, _ = self.fixed_strikes(alpha)
        g = self.inp.gap; cs = 0.0; ps = 0.0; FX0 = self.FX0; rf = self.inp.rf
        for obs in range(11):
            T_start = max(1 / 365, (month_start(obs) - self.inp.val_date).days / 365.0); T = T_start + 1 / 12
            F = self.FWD[obs]
            sc = sigma_eff(sig_call, T_start, T); sp = sigma_eff(sig_put, T_start, T)
            c = black76(F, K1[obs] / FX0, sc, T, rf) - black76(F, K2[obs] / FX0, sc, T, rf)
            p = black76(F, g.put_k1 / FX0, sp, T, rf, put=True) - black76(F, g.put_k2 / FX0, sp, T, rf, put=True)
            cs += c * self.Q_OBS[obs] * FX0 / 1e8; ps += p * self.Q_PUT_OBS[obs] * FX0 / 1e8
        return cs, ps

    def solve_alpha(self, sig_call, sig_put, lo=1.0, hi=1.6):
        """콜스프레드 프리미엄 = 풋스프레드 수취가 되는 α. 반환 (α, 구간 안에서 풀렸는지)."""
        f = lambda a: self.gap_premium(a, sig_call, sig_put)[0] - self.gap_premium(a, sig_call, sig_put)[1]
        if f(lo) < 0: return lo, False
        if f(hi) > 0: return hi, False
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            if f(mid) > 0: lo = mid
            else: hi = mid
        return 0.5 * (lo + hi), True

    def gap_flows(self, paths, pavg, fx, dm_i, dm_d, alpha, put):
        """고정 행사가 A안/B안 월별 현금흐름(원). 반환: 수취, 풋지급, 유효수량, 초과헤지 콜·풋(bbl)."""
        n = paths.shape[0]; g = self.inp.gap; NH = self.NH
        K1f, K2f, _ = self.fixed_strikes(alpha)
        K1 = np.broadcast_to(K1f, (n, 12)).copy(); K2 = np.broadcast_to(K2f, (n, 12)).copy()
        rec = np.zeros((n, 12)); pay = np.zeros((n, 12)); qeff = np.zeros((n, 12)); over = np.zeros((n, 12)); over_put = np.zeros((n, 12))
        for obs in range(11):
            col = NH + obs; bm = col + 1
            is_peak = (obs + 2) in g.peak_months
            red = ((1 - (g.reduce_pct_peak if is_peak else g.reduce_pct)) if dm_i[bm] < g.reduce_trigger else 1.0)
            q = self.Q_OBS[obs] * red; qp = (self.Q_PUT_OBS[obs] * red) if put else 0.0
            fuel_krw = pavg[:, col] * fx[col]
            rec[:, obs] = np.clip(fuel_krw - K1[:, obs], 0, K2[:, obs] - K1[:, obs]) * q
            if put:
                pay[:, obs] = np.clip(g.put_k1 - fuel_krw, 0, g.put_k1 - g.put_k2) * qp
            qeff[:, obs] = q
            cons = self.CONS_M[obs] * (0.875 * dm_i[bm] + 0.125 * dm_d[bm])
            over[:, obs] = max(0.0, q - cons); over_put[:, obs] = max(0.0, qp - cons)
        return rec, pay, qeff, over, over_put

    # ---- ① $197.4 콜 ----
    def pay1(self, pavg, fx, r1):
        NH = self.NH
        return self.N1_M[None, :] * r1 * np.maximum(pavg[:, NH:NH + 12] - self.inp.cap_intl, 0) * fx[NH:NH + 12]

    def prem1_total_krw(self, r1, sig):
        tot = 0.0
        for m in range(12):
            T_start = max(1 / 365, (month_start(m) - self.inp.val_date).days / 365.0); T = T_start + 1 / 12
            tot += black76(self.FWD[m], self.inp.cap_intl, sigma_eff(sig, T_start, T), T, self.inp.rf) * self.N1_M[m] * r1
        return float(tot * self.FX0)

    # ---- 평가 ----
    def evaluate(self, paths, strategies, fx=None, dm_i=None, dm_d=None):
        """전략별 연간(급유월 12개월) 예산 대비 헤지 후 초과(억원) 분포 요약."""
        fx = np.full(self.NM, self.FX0) if fx is None else np.asarray(fx, dtype=float)
        dm_i = np.ones(self.NM) if dm_i is None else np.asarray(dm_i, dtype=float)
        dm_d = np.ones(self.NM) if dm_d is None else np.asarray(dm_d, dtype=float)
        pavg = paths.mean(axis=2)
        fuel = self.fuel_cost_krw(pavg, fx, dm_i, dm_d); rev = self.surcharge_rev_krw(paths, fx, dm_i, dm_d)
        dev = (fuel - rev) - self.budget()[None, :]
        n = paths.shape[0]
        out = []
        for s in strategies:
            rec = np.zeros((n, 12)); pay = np.zeros((n, 12)); prem = np.zeros((n, 12))
            if s.kind == "gap":
                rec, pay, _, _, _ = self.gap_flows(paths, pavg, fx, dm_i, dm_d, s.alpha, s.put)
                if s.r1:
                    rec = rec + self.pay1(pavg, fx, s.r1)
            prem[:, 0] += s.premium_krw
            hedged = dev - rec + pay + prem
            annual = hedged.sum(axis=1) / 1e8
            cum = np.cumsum(hedged, axis=1) / 1e8
            peak = np.maximum(0, cum.max(axis=1))
            r = dict(id=s.id, mean=float(annual.mean()), p5=float(np.percentile(annual, 5)), p50=float(np.percentile(annual, 50)),
                     p95=float(np.percentile(annual, 95)), p99=float(np.percentile(annual, 99)), peak_p95=float(np.percentile(peak, 95)),
                     exceed={str(int(th)): float((annual > th).mean()) for th in self.inp.thresholds},
                     premium=float(prem.sum(axis=1).mean() / 1e8), receipt_mean=float(rec.sum(axis=1).mean() / 1e8),
                     put_pay_mean=float(pay.sum(axis=1).mean() / 1e8), annual=annual)
            out.append(r)
        return out
