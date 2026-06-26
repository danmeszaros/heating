#!/usr/bin/python3

import lib.sensor
import lib.config
import logging as log

# States
IDLE       = 0  # pumps off, no useful heat
PAUSED     = 1  # pumps off, mid-cycle, waiting for panel to recharge
HARVESTING = 2  # pumps on, heating boiler  (relay1=1, relay8=1)
OVERFLOW   = 3  # pumps on, dumping to ground  (relay1=1, relay8=0)

# Thresholds
START_GRADIENT    = 15.0  # panel must be this much hotter than boiler to start pumping
STOP_GRADIENT     = 10.0   # pause when gradient drops below this
MIN_TEMP          = 30.0  # absolute panel minimum — below this nothing useful is happening
BOILER_MAX        = 60.0  # redirect to ground above this to avoid boiling
BOILER_RESUME     = 58.0  # resume boiler harvest from overflow below this
STABILIZE_MIN     = 2     # minutes to wait after pump start before checking gradient exit
PANEL_RESUME_TEMP = 70.0  # variant B: resume from pause when panel reaches this absolute temp
PAUSED_TIMEOUT    = 25    # minutes to wait for panel to heatup

def panel_ready_to_resume(collectorTemp, boilerTemp):
    # Variant A: gradient-based — panel must be significantly hotter than boiler
    # return collectorTemp > boilerTemp + START_GRADIENT

    # Variant B: absolute threshold — wait until panel hits a fixed temperature
    return collectorTemp > max(PANEL_RESUME_TEMP, boilerTemp + START_GRADIENT + 5)

config = lib.config.read()

collectorStatus, collectorTemp = lib.sensor.getValue(config, "temp3")
boilerStatus,    boilerTemp    = lib.sensor.getValue(config, "temp2")
waterToGroundTemp              = lib.sensor.getValue(config, "temp6")[1]

currentState = int(lib.sensor.getValue(config, "state0")[1])
newState = currentState

log.info("state=%d  collector=%.1f  boiler=%.1f  gradient=%.1f",
         currentState, collectorTemp, boilerTemp, collectorTemp - boilerTemp)

if collectorStatus == lib.sensor.VALUE_ERROR or boilerStatus == lib.sensor.VALUE_ERROR:
    log.error("sensor read error, failing safe to ground loop")
    newState = OVERFLOW

elif currentState == IDLE:
    if boilerTemp >= BOILER_MAX and collectorTemp > MIN_TEMP:
        log.info("boiler already full, switching to overflow")
        newState = OVERFLOW
    elif panel_ready_to_resume(collectorTemp, boilerTemp) and boilerTemp < BOILER_MAX:
        log.info("panel warm enough, starting harvest")
        newState = HARVESTING

elif currentState == PAUSED:
    if collectorTemp < MIN_TEMP:
        log.info("panel too cold, going idle")
        newState = IDLE
    elif boilerTemp >= BOILER_MAX and collectorTemp > MIN_TEMP:
        log.info("boiler full while paused, switching to overflow")
        newState = OVERFLOW
    elif panel_ready_to_resume(collectorTemp, boilerTemp) and boilerTemp < BOILER_MAX:
        log.info("panel recharged (gradient=%.1f), resuming harvest", collectorTemp - boilerTemp)
        newState = HARVESTING
    elif lib.sensor.isValueStable(config, "state0", PAUSED_TIMEOUT):
        log.info("panel unable to heat up in given time. cooling down")
        newState = OVERFLOW

elif currentState == HARVESTING:
    # Boiler full: switch to overflow immediately, no stabilization wait needed
    if boilerTemp > BOILER_MAX:
        log.info("boiler at max, switching to overflow")
        newState = OVERFLOW
    # Wait for panel/pipe temperatures to stabilize after pump start
    elif not lib.sensor.isValueStable(config, "state0", STABILIZE_MIN):
        log.info("stabilizing after pump start")
    elif collectorTemp - boilerTemp < STOP_GRADIENT:
        log.info("gradient too low (%.1f), pausing to let panel recharge", collectorTemp - boilerTemp)
        newState = PAUSED

elif currentState == OVERFLOW:
    if collectorTemp < MIN_TEMP:
        log.info("panel too cold, going idle")
        newState = IDLE
    elif not lib.sensor.isValueStable(config, "state0", 15):
        log.info("staying in cooling mode for 15 minutes")
    elif waterToGroundTemp > 17 and boilerTemp < BOILER_RESUME:
        log.info("waterToGroundTemp > 17 and boilerTemp < BOILER_RESUME, resuming harvest")
        newState = PAUSED

else:
    log.warning("unknown state %d, resetting to idle", currentState)
    newState = IDLE

# Apply relays
if newState in (IDLE, PAUSED):
    lib.sensor.setValue(config, "relay1", 0.0)
    lib.sensor.setValue(config, "relay8", 0.0)
elif newState == HARVESTING:
    lib.sensor.setValue(config, "relay1", 1.0)
    lib.sensor.setValue(config, "relay8", 1.0)
elif newState == OVERFLOW:
    lib.sensor.setValue(config, "relay1", 1.0)
    lib.sensor.setValue(config, "relay8", 0.0)

if currentState != newState:
    log.info("state change: %d -> %d", currentState, newState)

lib.sensor.setValue(config, "state0", float(newState))
