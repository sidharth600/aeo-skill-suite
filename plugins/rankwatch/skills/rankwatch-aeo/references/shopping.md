# AI shopping (stores only)

Shopping answers (ChatGPT shopping cards, Google AI Mode product panels) pick products and
retailers, not just brands. A brand can be named in text and still lose the sale on the card.

## Read in this order

1. **Overview** (`GET projects/{p}/shopping/overview`): products seen, your share of products,
   retailers, featured rate.
2. **Strategy** (`GET …/shopping/strategy`, fixed last 5 days): SWOT and 4Ps. Use it as a list of
   leads; confirm each with tables below before it becomes an action.
3. **Retailer gaps** (`GET …/shopping/gaps`, `POST …/retailers-table`, `GET …/retailer-presence-mix`):
   retailers that list rivals but not you. Rank by how many shopping answers each appears in.
4. **Products** (`POST …/products-table`, `GET …/product-leaders`, `GET …/product?…`): which of
   your SKUs appear, which rival SKUs win, ratings and review counts shown.
5. **Prices** (`prompts/detail` → `entities[].retailers[]` with `price_amount`,
   `price_currency`, `is_buybox_winner`): the price AI shows per retailer versus your real price.
6. **Your store** (`GET …/shopping/store`, `POST …/store-table`): how often your own store is the
   retailer shown.

## Actions that follow

- **Missing on a retailer the answers use:** create or fix the listing (title with the product
  type, full specs, current price and stock, images, reviews).
- **Wrong or stale price shown:** fix the retailer feed or listing; on your own store keep
  `Product` structured data and Merchant Center feed identical to the page
  (`references/technical.md`, "Product data and shopping").
- **Rival SKU wins on rating:** genuine review collection on the retailer the answers cite; never
  incentivized or fake reviews.
- **Attribute gap on the card** (from perception): put the spec in the listing title and bullets.

Measure with retailer presence rate and featured rate over the same window before and after.
