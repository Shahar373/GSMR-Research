# Driver interface of a GSM-R cab radio

This page explains purposes and design. It contains no operating instructions.

## What the driver's radio is for

| Purpose | Explanation | Standard |
|---|---|---|
| Talking to controllers | The main working channel. Different controllers have different roles, for example traffic control and power supply. | (STD-E001) |
| Talking to other drivers | Group calls in an area, and a link between drivers of one train | (STD-E001) (STD-E008) |
| Talking to train staff | Reaching the conductor by role, not by number | (STD-E001) |
| Railway emergency communication | A warning to those concerned in a defined area. It exists in a train and a shunting version. | (STD-E006) |
| Public address and intercom | The radio can connect to the train's own loudspeaker and intercom line, often through a UIC 568 interface | (STD-E001) (FW-E012) |

## Two kinds of addressing

- **Functional addressing** answers "who has this role now?" The number belongs to the role, not to the device (STD-E005).
- **Location-dependent addressing** answers "who is responsible here?" The network picks the controller from the train's position (STD-E005).

For someone used to DMR or P25, both are number translation done by the network. The radio ID stays the same while the role number moves.

## Why the panel looks the way it does

EIRENE asks for a display, a control panel, a loudspeaker and a handset (STD-E002). This explains the features shared by all makes:

- **Few fixed keys for frequent or critical functions,** always in the same place.
- **Softkeys beside the display** for everything else, so functions can change without new hardware.
- **A red, protected emergency key.**
- **Standard symbols** so that a driver recognizes them on any make. Funkwerk cites a CENELEC symbol standard for the MMIS keys (source S-FW-MMIS-DS).
- **Handset and loudspeaker** together, so that a call can be heard before the driver picks up.

Because these features follow a common standard, **a red key and a column of symbols do not prove a Funkwerk product.**

## Panel functions mapped to the standard

| Key on the MMIC (FW-E006) | EIRENE function |
|---|---|
| Emergency call | Railway emergency call, FRS 13 |
| Call to secondary controller | Controller call, FRS 5.2.2 |
| Call to conductor | Call to train staff, FRS 5.2.2 |
| Call to train public address | Public address connection, FRS 5.2.1 |
| Train to train call | Call to other drivers in the area, FRS 5.2.2 |
| Up, down, enter, menu | General operation, FRS 5.4 |
| Reset | Manufacturer function |

The mapping is DERIVED from the key names and the clause titles.

ISR's TRAXX parts list contains the MMIC, a CR26 and a handset (ISR-E065) (ISR-E066) (ISR-E067). It does not say which functions are enabled.

## Voice panel and ETCS display

The radio panel serves conversation. The ETCS display serves train control. They may sit next to each other, and some designs show radio functions on a second ETCS display (FW-E021).
