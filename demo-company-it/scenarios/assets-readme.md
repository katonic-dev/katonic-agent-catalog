# Note for README.md: IT assets

| System | Path | What it holds | Operations |
|---|---|---|---|
| assets | /assets | Hardware and software asset management with device management: the device models with their end-of-support dates, the devices with their holder, state, encryption and last check-in, the stock, the approved software with the seats bought and the seats each person holds, and beside them the licence, renewal, register, refresh, patch and compliance records the agents read | 0 |

Things to know

- A device id is DVC- and the number of its holder's id; a seat id is SEAT- with the product's number and the holder's number. `list_assets_of_person` gives everything one person holds.
- Every date of use, check-in and end of support is a day counted from the company date.
