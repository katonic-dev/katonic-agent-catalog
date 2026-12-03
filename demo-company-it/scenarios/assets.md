## IT assets (system: assets)

The hardware and software asset system, with device management, holds the device models with their warranty years and end-of-support dates, every device with its model, serial, holder, state, encryption and last check-in, the devices in stock, the software products of the approved catalogue with the seats bought and their price, and the seats each person holds with the date each was last used. Each part an agent reads sits beside these, with its own section below.

### Devices and software

| What | Ids | Notes |
|---|---|---|
| Device models | MDL-1 to MDL-7 | MDL-1 Standard laptop, 14-inch; MDL-2 Engineering laptop, 16-inch; MDL-3 Rugged tablet; MDL-4 Plant floor desktop; MDL-5 Company phone; MDL-6 Standard laptop, 14-inch, earlier model; MDL-7 Handheld scanner |
| Devices | DVC- and the number of the holder's id, for example DVC-3018; a second device of the same holder adds -2 | 201 in use, each from the holder's role profile |
| Stock | DVC-9001 to DVC-9010 | 10 devices in stock |
| Software | SWP-1 to SWP-6 | the approved catalogue, each with the seats bought, the price of a seat for a year and the contract owner |
| Seats | SEAT- with the product's number and the holder's number, for example SEAT-1-3018 | 241 seats, each with the date it was last used |

- `get_device` with `DVC-3018` gives the engineering laptop of Kit Sandercock (EMP-3018), encrypted and managed.
- `get_device` with `DVC-9999` answers 404: "No device with id DVC-9999. The asset system holds no device with that id."
