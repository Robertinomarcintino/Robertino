# -*- coding: utf-8 -*-
"""Unit description and frozen unit list of the exact-indicator track (PLAN 11.1; brief section 1).

A UNIT is one setup on ONE instrument and ONE chart timeframe, with an optional higher timeframe of a direction layer. ``Unit`` is a frozen, hashable value that holds everything needed to rebuild the unit
from nothing: instrument, chart timeframe, higher timeframe, components (which indicator, role, output keys, parameters, own timeframe, warm-up bars), entry rule, exit rule. Nothing is derived from results.

Ids
  setup_id   given by the list, or derived: "S" + first 12 hex of SHA-256 of the canonical JSON of the RULES (components without warm-up, entry, exit, higher timeframe). Same rules on another instrument
             or chart timeframe: same setup id.
  unit_id    "<setup_id>|<instrument>|<tf>"
  rules_hash SHA-256 (64 hex) of the canonical JSON of everything: schema, setup id, instrument, tf, htf, components with warm-up, entry, exit. Canonical = json.dumps(sort_keys=True, separators=(",", ":")).

FROZEN UNIT LIST (JSON file written by the lead's addendum tooling; its SHA-256 is passed to run_level.py on the command line and checked against the file's bytes):

    {
      "schema": "p3_exact_units/1",
      "list_id": "<text>", "level": "<text>", "addendum": "<text>",
      "n_units": 1,
      "units": [ { "setup_id": "<optional>", "instrument": "EURUSD", "tf": "H1", "htf": null | "H4" | "D1", "htf_align": "close" (default) | "next_open",
                   "fill_at": "signal_close" (default; the owner's definition: an event known at the close of a bar is filled AT THAT CLOSE) | "next_open" (the lead's earlier M1),
                   "components": [ {"name": "a", "indicator": "supertrend", "role": "signal", "keys": ["buy", "sell"], "params": {}, "tf": null, "warmup": 9} ],
                   "entry": <rule node>,
                   "exit": { ... optional, defaults below ... },
                   "unit_id": "<optional, checked>", "rules_hash": "<optional, checked>" } ]
    }

  component.role   one of direction, signal, zone, own_exit, own_stop, own_target (documentation of what the component is used for; the rule nodes decide the use)
  component.tf     null = the unit's chart timeframe; else the higher timeframe (must equal the unit's "htf"). component.warmup = warm-up bars in bars of the component's OWN timeframe (from the addendum)
  rule node (entry), see signals.eval_node:
      {"op": "flip",  "comp": "a", "key": "<state key>"}                                        long where the state becomes +1, short where it becomes -1
      {"op": "marks", "comp": "a", "long_key": "<event key>"|null, "short_key": "<event key>"|null}
      {"op": "zone",  "comp": "a", "indicator": "<short>", "zone": <index or name in roles.py>, "long_label": "<label>"|null, "short_label": "<label>"|null}
      {"op": "any",   "nodes": [<node>, ...]}                                                       union of the events of several nodes (long with long, short with short)
      {"op": "agree", "a": <node>, "b": <node>, "k": 1|2|3}
      {"op": "gate",  "events": <node>, "state": {"comp": "b", "key": "<state key>"}}
  exit rule (every field optional; these are the defaults):
      {"sides": "both" | "long" | "short",                    # sides the unit enters (an opposite event still closes a position when opposite_exits is true)
       "opposite_exits": true,                                # M2: an opposite entry event closes the position at the next open (and opens the opposite side at that open if the side is traded)
       "own_exits": [ {"comp": "a", "key": "<event key>", "closes": "long" | "short" | "both"} ],   # M5
       "state_exits": [ {"comp": "a", "key": "<state key>"} ],         # C8: a long is closed at the next open when the state is not +1 at a bar's close, a short when it is not -1
       "stop":   {"mode": "atr", "atr_len": 14, "mult": 1.5}                                       # M3
              | {"mode": "breakeven", "atr_len": 14, "mult": 1.5, "trigger_r": 1.0}                      # E2 (round four); optional "lock_r": 0.25 (DEV-2) = stop to fill + lock_r x R
              | {"mode": "trail_band", "comp": "b", "long_key": "<line key>", "short_key": "<line key>", "init": {"atr_len": 14, "mult": 1.5}}   # E3 (round four)
              | {"mode": "own_fixed" | "own_trailing", "comp": "a", "long_key": "<level key>", "short_key": "<level key>", "follow_as_is": false},   # M4 (follow_as_is: trailing level followed as it is)
       "target": {"mode": "none"} | {"mode": "r_multiple", "r": 2.0} | {"mode": "own_fixed", "comp": "a", "long_key": "<level key>", "short_key": "<level key>"},
       "max_bars": 0,                                         # 0 = no bar limit
       "structure": {"L": 5}}                                 # Part S (optional, absent = no structure exit): a long ends at the close of a bar whose bid close is below the last confirmed swing low of L bars,
                                                              # a short when it is above the last confirmed swing high (structure.py)
  entry mode (optional unit field ``entry_mode``; absent = {"mode": "signal_close"}: the fill at the close of the signal bar, byte for byte as before):
      {"mode": "pullback", "level": 0.5, "wait": 5, "trigger": "close_back" | "touch"}                 # Part P: see kernel.py (step 3b) and the list maker's text
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

SCHEMA = "p3_exact_units/1"
ROLES = ("direction", "signal", "zone", "own_exit", "own_stop", "own_target")
FILL_AT = ("signal_close", "next_open")
TIMEFRAMES = ("M15", "H1", "H4", "D1")
TF_SECONDS = {"M15": 900, "H1": 3600, "H4": 14400, "D1": 86400}
DEFAULT_EXIT = {"sides": "both", "opposite_exits": True, "own_exits": [], "state_exits": [], "stop": {"mode": "atr", "atr_len": 14, "mult": 1.5}, "target": {"mode": "none"}, "max_bars": 0}


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def sha256_file(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@dataclass(frozen=True)
class Component:
    name: str
    indicator: str
    role: str
    keys: tuple
    params_json: str
    tf: object          # None or a timeframe code
    warmup: int

    @property
    def params(self) -> dict:
        return json.loads(self.params_json)

    def to_dict(self, with_warmup: bool = True) -> dict:
        d = {"name": self.name, "indicator": self.indicator, "role": self.role, "keys": list(self.keys), "params": self.params, "tf": self.tf}
        if with_warmup:
            d["warmup"] = int(self.warmup)
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Component":
        if d["role"] not in ROLES:
            raise ValueError("component %r: role %r not in %s" % (d["name"], d["role"], ROLES))
        w = int(d["warmup"])
        if w < 0:
            raise ValueError("component %r: negative warm-up" % d["name"])
        return cls(str(d["name"]), str(d["indicator"]), str(d["role"]), tuple(d.get("keys", ())), canonical(d.get("params", {})), d.get("tf"), w)


ENTRY_TRIGGERS = ("close_back", "touch")
PULLBACK_DEFAULTS = {"level": 0.5, "wait": 5, "trigger": "close_back"}


def normalize_entry_mode(em) -> dict | None:
    """Part P: None for the default mode (signal_close: the field is then left out of the unit dict, the rules hash and the setup id), else the pullback mode with every default written out."""
    if em is None:
        return None
    em = dict(em)
    mode = em.pop("mode", "signal_close")
    if mode == "signal_close":
        if em:
            raise ValueError("entry mode signal_close takes no other field, got %s" % sorted(em))
        return None
    if mode != "pullback":
        raise ValueError("entry mode %r unknown (signal_close or pullback)" % (mode,))
    bad = set(em) - set(PULLBACK_DEFAULTS)
    if bad:
        raise ValueError("unknown pullback field(s): %s" % sorted(bad))
    out = {"mode": "pullback", **{k: em.get(k, dv) for k, dv in PULLBACK_DEFAULTS.items()}}
    out["level"] = float(out["level"])
    out["wait"] = int(out["wait"])
    if not (0.0 <= out["level"] <= 1.0):
        raise ValueError("pullback level must lie between 0 and 1 (share of the signal candle's range), got %r" % out["level"])
    if out["wait"] < 1:
        raise ValueError("pullback wait must be at least 1 candle")
    if out["trigger"] not in ENTRY_TRIGGERS:
        raise ValueError("pullback trigger %r unknown (%s)" % (out["trigger"], ", ".join(ENTRY_TRIGGERS)))
    return out


def normalize_exit(ex: dict | None) -> dict:
    """Exit rule with every default written out (so that equal rules have equal hashes)."""
    ex = dict(ex or {})
    bad = set(ex) - set(DEFAULT_EXIT) - {"structure"}
    if bad:
        raise ValueError("unknown exit rule field(s): %s" % sorted(bad))
    out = {k: json.loads(json.dumps(ex.get(k, dv))) for k, dv in DEFAULT_EXIT.items()}
    if out["sides"] not in ("both", "long", "short"):
        raise ValueError("sides must be both / long / short")
    st = out["stop"]
    if st["mode"] == "atr":
        st.setdefault("atr_len", 14)
        st.setdefault("mult", 1.5)
        if not (float(st["mult"]) > 0 and int(st["atr_len"]) >= 1):
            raise ValueError("atr stop needs mult > 0 and atr_len >= 1")
    elif st["mode"] == "breakeven":                          # E2: first stop as the ATR stop; R = that distance; the stop moves to the fill price from the bar after a bar reached fill +/- trigger_r x R
        st.setdefault("atr_len", 14)
        st.setdefault("mult", 1.5)
        st.setdefault("trigger_r", 1.0)
        if not (float(st["mult"]) > 0 and int(st["atr_len"]) >= 1 and float(st["trigger_r"]) > 0):
            raise ValueError("break-even stop needs mult > 0, atr_len >= 1 and trigger_r > 0")
        if "lock_r" in st:                                   # DEV-2: optional locked profit; absent or 0 = the fill (then the key is dropped, so earlier units keep their hashes)
            if not (0.0 <= float(st["lock_r"]) < float(st["trigger_r"])):
                raise ValueError("break-even lock_r must be >= 0 and below trigger_r")
            if float(st["lock_r"]) == 0.0:
                del st["lock_r"]
    elif st["mode"] == "trail_band":                         # E3: first stop as the ATR stop (init); then the line of component ``comp`` (role own_stop) trails it
        init = st.setdefault("init", {})
        init.setdefault("atr_len", 14)
        init.setdefault("mult", 1.5)
        if not (float(init["mult"]) > 0 and int(init["atr_len"]) >= 1):
            raise ValueError("trail_band init needs mult > 0 and atr_len >= 1")
        for k in ("comp", "long_key", "short_key"):
            if not st.get(k):
                raise ValueError("trail_band stop needs %r" % k)
    elif st["mode"] in ("own_fixed", "own_trailing"):
        st.setdefault("follow_as_is", False)
        for k in ("comp", "long_key", "short_key"):
            if not st.get(k):
                raise ValueError("own stop needs %r" % k)
        if st["mode"] == "own_fixed" and st["follow_as_is"]:
            raise ValueError("follow_as_is only applies to own_trailing")
    else:
        raise ValueError("stop mode %r" % st["mode"])
    tg = out["target"]
    if tg["mode"] == "own_fixed":
        for k in ("comp", "long_key", "short_key"):
            if not tg.get(k):
                raise ValueError("own target needs %r" % k)
    elif tg["mode"] == "r_multiple":                          # E4: price = fill +/- r x R, R = the first stop distance
        if not float(tg.get("r", 0)) > 0:
            raise ValueError("r_multiple target needs r > 0")
    elif tg["mode"] != "none":
        raise ValueError("target mode %r" % tg["mode"])
    for e in out["own_exits"]:
        if e.get("closes") not in ("long", "short", "both") or not e.get("comp") or not e.get("key"):
            raise ValueError("own_exits entries need comp, key and closes (long / short / both)")
    for e in out["state_exits"]:
        if set(e) != {"comp", "key"} or not e.get("comp") or not e.get("key"):
            raise ValueError("state_exits entries need exactly comp and key")
    if "structure" in ex:                                       # Part S: written only when present, so that every older rule keeps its hash
        stc = dict(ex["structure"])
        if set(stc) != {"L"} or int(stc["L"]) < 1:
            raise ValueError("structure exit needs exactly {\"L\": a whole number >= 1}")
        out["structure"] = {"L": int(stc["L"])}
    out["max_bars"] = int(out["max_bars"])
    if out["max_bars"] < 0:
        raise ValueError("max_bars must be >= 0")
    out["opposite_exits"] = bool(out["opposite_exits"])
    return out


@dataclass(frozen=True)
class Unit:
    setup_id: str
    instrument: str
    tf: str
    htf: object
    components: tuple
    entry_json: str
    exit_json: str
    htf_align: str = "close"       # A1: close (default) | next_open (the first build); part of rules_hash
    fill_at: str = "signal_close"  # C10: signal_close (the owner's definition, default) | next_open (the lead's M1); part of rules_hash and setup_id
    entry_mode_json: str = ""      # Part P: "" = the default (fill at the close of the signal bar); else the canonical JSON of the pullback mode; part of rules_hash and setup_id only when set

    # ---------------------------------------------------------------- construction
    @classmethod
    def from_dict(cls, d: dict) -> "Unit":
        comps = tuple(Component.from_dict(c) for c in d["components"])
        entry = json.loads(canonical(d["entry"]))
        ex = normalize_exit(d.get("exit"))
        em = normalize_entry_mode(d.get("entry_mode"))
        u = cls(str(d.get("setup_id") or ""), str(d["instrument"]), str(d["tf"]), d.get("htf"), comps, canonical(entry), canonical(ex), str(d.get("htf_align", "close")), str(d.get("fill_at", "signal_close")),
                canonical(em) if em else "")
        if not u.setup_id:
            u = cls(u.rules_setup_id(), u.instrument, u.tf, u.htf, u.components, u.entry_json, u.exit_json, u.htf_align, u.fill_at, u.entry_mode_json)
        u.validate()
        for k, want in (("unit_id", u.unit_id), ("rules_hash", u.rules_hash)):
            if d.get(k) is not None and d[k] != want:
                raise ValueError("unit %s: %s in the list is %s, rebuilt from the rules it is %s" % (u.unit_id, k, d[k], want))
        return u

    # ---------------------------------------------------------------- views
    @property
    def entry(self) -> dict:
        return json.loads(self.entry_json)

    @property
    def exit(self) -> dict:
        return json.loads(self.exit_json)

    @property
    def entry_mode(self) -> dict:
        """The entry mode with its fields; the default is {"mode": "signal_close"}."""
        return json.loads(self.entry_mode_json) if self.entry_mode_json else {"mode": "signal_close"}

    def component(self, name: str) -> Component:
        for c in self.components:
            if c.name == name:
                return c
        raise KeyError("unit %s has no component %r" % (self.unit_id, name))

    def rules_setup_id(self) -> str:
        r = {"schema": SCHEMA, "htf": self.htf, "htf_align": self.htf_align, "fill_at": self.fill_at, "components": [c.to_dict(with_warmup=False) for c in self.components], "entry": self.entry, "exit": self.exit}
        if self.entry_mode_json:
            r["entry_mode"] = self.entry_mode
        return "S" + sha256_text(canonical(r))[:12]

    @property
    def unit_id(self) -> str:
        return "%s|%s|%s" % (self.setup_id, self.instrument, self.tf)

    def to_dict(self, with_hash: bool = False) -> dict:
        d = {"schema": SCHEMA, "setup_id": self.setup_id, "instrument": self.instrument, "tf": self.tf, "htf": self.htf, "htf_align": self.htf_align, "fill_at": self.fill_at, "components": [c.to_dict() for c in self.components],
             "entry": self.entry, "exit": self.exit}
        if self.entry_mode_json:
            d["entry_mode"] = self.entry_mode
        if with_hash:
            d["unit_id"] = self.unit_id
            d["rules_hash"] = self.rules_hash
        return d

    @property
    def rules_hash(self) -> str:
        return sha256_text(canonical(self.to_dict(with_hash=False)))

    # ---------------------------------------------------------------- checks
    def validate(self, check_indicators: bool = False) -> None:
        """Structure checks (no data). With check_indicators the indicator modules are imported and every key is checked against META['outputs']."""
        from . import signals as S
        if self.htf_align not in S.HTF_ALIGN:
            raise ValueError("unit %s: htf_align %r not in %s" % (self.unit_id, self.htf_align, S.HTF_ALIGN))
        if self.fill_at not in FILL_AT:
            raise ValueError("unit %s: fill_at %r not in %s" % (self.unit_id, self.fill_at, FILL_AT))
        if self.entry_mode_json and self.fill_at != "signal_close":
            raise ValueError("unit %s: a pullback entry needs fill_at signal_close" % self.unit_id)
        if self.tf not in TIMEFRAMES:
            raise ValueError("unit %s: chart timeframe %r not in %s" % (self.unit_id, self.tf, TIMEFRAMES))
        if self.htf is not None:
            if self.htf not in TIMEFRAMES or TF_SECONDS[self.htf] <= TF_SECONDS[self.tf]:
                raise ValueError("unit %s: higher timeframe %r must be longer than %s" % (self.unit_id, self.htf, self.tf))
        names = [c.name for c in self.components]
        if len(set(names)) != len(names):
            raise ValueError("unit %s: duplicate component names" % self.unit_id)
        for c in self.components:
            if c.tf is not None and c.tf != self.htf:
                raise ValueError("unit %s: component %r has tf %r, the unit's higher timeframe is %r" % (self.unit_id, c.name, c.tf, self.htf))
        used = S.node_components(self.entry)
        ex = self.exit
        used |= {e["comp"] for e in ex["own_exits"]} | {e["comp"] for e in ex["state_exits"]}
        if ex["stop"]["mode"] in ("own_fixed", "own_trailing", "trail_band"):
            used.add(ex["stop"]["comp"])
        if ex["target"]["mode"] == "own_fixed":
            used.add(ex["target"]["comp"])
        missing = used - set(names)
        if missing:
            raise ValueError("unit %s: rules refer to unknown component(s) %s" % (self.unit_id, sorted(missing)))
        if check_indicators:
            from .engine import _indicator_module
            for c in self.components:
                meta = _indicator_module(c.indicator).META
                for k in c.keys:
                    if k not in meta["outputs"]:
                        raise ValueError("unit %s: component %r key %r is not an output of %s" % (self.unit_id, c.name, k, c.indicator))

    # ---------------------------------------------------------------- warm-up (M9)
    def warmup_by_component(self) -> dict:
        return {c.name: int(c.warmup) for c in self.components}


# ---------------------------------------------------------------------------------------------------------------------------------------------------- frozen list
class UnitListError(ValueError):
    pass


def load_unit_list(path, expected_sha256: str) -> tuple:
    """Read a frozen unit list. The SHA-256 of the file's bytes must equal ``expected_sha256`` (UnitListError otherwise, before anything is parsed). Returns (units, header, sha256)."""
    p = Path(path)
    raw = p.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != str(expected_sha256).strip().lower():
        raise UnitListError("unit list %s has SHA-256 %s, expected %s: refusing to run" % (p, sha, expected_sha256))
    d = json.loads(raw.decode("utf-8"))
    if d.get("schema") != SCHEMA:
        raise UnitListError("schema %r, expected %r" % (d.get("schema"), SCHEMA))
    units = tuple(Unit.from_dict(u) for u in d["units"])
    if d.get("n_units") is not None and int(d["n_units"]) != len(units):
        raise UnitListError("n_units says %s, the list holds %d" % (d["n_units"], len(units)))
    ids = [u.unit_id for u in units]
    if len(set(ids)) != len(ids):
        raise UnitListError("duplicate unit ids in the list")
    header = {k: d.get(k) for k in ("list_id", "level", "addendum", "n_units")}
    return units, header, sha
