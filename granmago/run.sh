#!/usr/bin/with-contenv bashio

export DATA_DIR=/data
export PORT=8787

# 1.5.0 saved every strategy knob. Those keys are gone from the schema.
# Supervisor only warns about unknown options, but a later save can reject
# them. Drop them when the Supervisor API answers. If it does not, the
# process still starts: server.py ignores these keys.
options_json="$(bashio::addon.options 2>/dev/null || true)"
obsolete=(
  scan_seconds
  trailing_enabled
  trailing_activation_pct
  trailing_distance
  entry_threshold
  partial_tp_r
  partial_tp_fraction
  partial_move_breakeven
  stop_mode
  stop_atr_period
  stop_atr_mult
  trailing_activation_r
  trailing_keep_tp
  pair_cooldown_minutes
  max_same_direction_risk_r
  regime_filter
  regime_adx_min
  regime_er_min
  strategy
  granmago_variant
  granmago_max_adds
  granmago_max_hold_bars
  granmago_breakeven_r
  granmago_stop_pad_pct
  granmago_style
  granmago_setups
)
for key in "${obsolete[@]}"; do
  if [ -n "${options_json}" ] && bashio::jq.exists "${options_json}" ".${key}"; then
    bashio::log.info "Quitando la opción obsoleta ${key}"
    bashio::addon.option "${key}" || bashio::log.warning "No se pudo quitar ${key}; el servidor la ignora"
  fi
done

export LOG_LEVEL="$(bashio::config 'log_level')"
export RISK_PCT="$(bashio::config 'risk_pct')"
export LEVERAGE="$(bashio::config 'leverage')"
export INITIAL_BALANCE="$(bashio::config 'initial_balance')"
export MAX_POSITIONS="$(bashio::config 'max_positions')"
export FEE_PCT_PER_SIDE="$(bashio::config 'fee_pct_per_side')"
export SLIPPAGE_PCT_PER_SIDE="$(bashio::config 'slippage_pct_per_side')"
# bashio prints one symbol per line. An empty array prints nothing, but
# config.exists is still true, so PAIRS is exported as an empty string.
# server.py treats that empty string as the 28-pair book and does not keep
# a stale list from state.json. A missing key is not exported.
# Trading (1.7.0). Paper by default. Demo only when trading_mode=demo; live is
# rejected by the server. Secrets are passed via the environment only, never
# echoed: no "set -x", no logging of these variables.
export TRADING_MODE="$(bashio::config 'trading_mode')"
export KILL_SWITCH="$(bashio::config 'kill_switch')"
if bashio::config.has_value 'blofin_api_key'; then
  export BLOFIN_API_KEY="$(bashio::config 'blofin_api_key')"
fi
if bashio::config.has_value 'blofin_api_secret'; then
  export BLOFIN_API_SECRET="$(bashio::config 'blofin_api_secret')"
fi
if bashio::config.has_value 'blofin_api_passphrase'; then
  export BLOFIN_API_PASSPHRASE="$(bashio::config 'blofin_api_passphrase')"
fi
if bashio::config.has_value 'control_token'; then
  export CONTROL_TOKEN="$(bashio::config 'control_token')"
fi
# 1.8.0: fiscal journal export to /share (map share:rw). Not secret.
if bashio::config.has_value 'fiscal_export_dir'; then
  export FISCAL_EXPORT_DIR="$(bashio::config 'fiscal_export_dir')"
fi
if bashio::config.has_value 'fiscal_export_minutes'; then
  export FISCAL_EXPORT_MINUTES="$(bashio::config 'fiscal_export_minutes')"
fi
if bashio::config.has_value 'fiscal_export_timeout_seconds'; then
  export FISCAL_EXPORT_TIMEOUT_SECONDS="$(bashio::config 'fiscal_export_timeout_seconds')"
fi
# 1.8.16: strategy parameters configurable again. Missing keys are not exported,
# so the server keeps its defaults (minRR 0.75, max stop 6 %, momentum exit on).
if bashio::config.has_value 'granmago_min_rr'; then
  export GRANMAGO_MIN_RR="$(bashio::config 'granmago_min_rr')"
fi
if bashio::config.has_value 'granmago_max_stop_pct'; then
  export GRANMAGO_MAX_STOP_PCT="$(bashio::config 'granmago_max_stop_pct')"
fi
if bashio::config.has_value 'granmago_momentum_exit'; then
  export GRANMAGO_MOMENTUM_EXIT="$(bashio::config 'granmago_momentum_exit')"
fi
if bashio::config.exists 'pairs'; then
  export PAIRS="$(bashio::config 'pairs')"
fi

exec python -u /app/server.py
