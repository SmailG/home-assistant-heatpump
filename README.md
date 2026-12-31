# home-assistant-heatpump

Home Assistant setup for a Power World PW060-DKZLRS-E R290 heat pump, read and controlled through the Tuya cloud
(custom integration `config/custom_components/pw_heatpump`, dashboard and chart card), with live readings also from a receive-only
RS485 tap on the pump's own bus. Runs on a home server; this
repo tracks its configuration without secrets or runtime state.

- How it fits together, commands and pitfalls: [CLAUDE.md](CLAUDE.md)
- The pump itself (manuals, settings, factory parameters, faults): [docs/heatpump_manuals_and_parameters.md](docs/heatpump_manuals_and_parameters.md)
