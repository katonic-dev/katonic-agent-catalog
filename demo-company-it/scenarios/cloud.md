## Cloud costs (system: cloud)

The cloud cost management system holds the company's cloud accounts with their environment, owner and default cost centre, and the price of each size it runs. The cloud provider is simulated, and so is every price. Each part an agent reads sits beside these, with its own section below.

### Cloud accounts and prices

| What | Ids | Notes |
|---|---|---|
| Cloud accounts | CLA-1 to CLA-4 | CLA-1 Production; CLA-2 Staging; CLA-3 Development; CLA-4 Data platform |
| Prices | the sizes of the price list | 8 sizes, each with its virtual processors, memory and price per hour in USD |

- `get_cloud_account` with `CLA-1` gives the production account, owned by Hal Kernick (EMP-3603).
- `get_cloud_account` with `CLA-9` answers 404: "No cloud account with id CLA-9. The cloud accounts are CLA-1 to CLA-4."
