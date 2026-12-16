# SolarMax SX10 string inverter — service manual (synthetic)
equipment: SX10
## Safety
- DANGER: DC side remains live while the PV array is lit. Open the DC isolator and wait 5 minutes before opening the cover.
- Use insulated tools rated 1000 V DC. Wear arc-flash PPE class 1.
## Error codes
| Code | Meaning | Likely causes | Checks |
|---|---|---|---|
| E101 | Grid overvoltage | Grid voltage above 253 V; long AC cable; transformer tap too high | Measure AC voltage at the inverter terminals at peak production; check cable cross-section |
| E204 | Insulation fault (riso low) | Damaged DC cable; water in a connector; faulty PV module | Measure insulation resistance per string with a 1000 V tester; inspect MC4 connectors |
| E310 | Fan failure | Blocked air inlet; fan motor worn | Clean the inlet filter; check fan spins at start-up; replace fan kit FK-10 |
| E402 | Communication loss | Wi-Fi dongle lost connection; router changed | Re-pair dongle via app; check signal strength > -70 dBm |
## Parts
- FK-10 fan kit; DC isolator DI-1000; Wi-Fi dongle WD-2
## Escalation
Escalate to a specialist when insulation resistance is below 0.5 MΩ on more than one string or when the inverter shows burn marks.
