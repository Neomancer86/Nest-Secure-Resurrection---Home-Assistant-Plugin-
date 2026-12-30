# Nest Secure (local) for Home Assistant

Unofficial integration. Needs a running
[nest-secure-resurrection](https://github.com/osahum/nest-secure-resurrection)
server, which speaks OpenWeave to the Guard. This integration uses that server's
local API.

## Install
[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Neomancer86&repository=Nest-Secure-Resurrection---Home-Assistant-Plugin-&category=integration)

OR 
1. Set up the server and pair the Guard and Detects, following its README.
2. Copy `custom_components/nest_secure_local` into `<config>/custom_components/`.
3. Restart Home Assistant.
4. Settings > Devices & services > Add integration > "Nest Secure (local)".
5. Enter `http://<server-ip>:8420` and the access token, found on the server in
   `data/owner-service-v2/accounts/api-token`.

## Entities
- Guard: alarm panel (with who changed it, trigger and faults), activity events,
  motion, tamper, power, charging, connectivity, problem, battery, Nest Tags,
  motion test, alarm settings and delays
- Each Detect: open/closed, motion, tamper, button presses, battery readings and
  health, last motion, last seen, connectivity, chime, pathlight, placement and
  arming settings

Passcodes, Nest Tag enrolment and sensor pairing stay in the server's setup page.

## Limits
- Disarming needs your Nest passcode. Arming does not.
- The API is plain HTTP: keep it on your own network.
- Don't rely on this as your only protection against intrusion.
- 
