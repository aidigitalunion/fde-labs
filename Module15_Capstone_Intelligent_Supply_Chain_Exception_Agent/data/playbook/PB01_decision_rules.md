# PB01 Supply exception decision rules (Kempen Supply, v4.2)

## Is action needed?
If the stock above safety stock at the delivering DC covers the customer order, no action is needed: decision "monitor".

## Choosing between options that fully cover the shortage in time
Only options that arrive before the customer due date (feasible) and cover the full shortage are considered.
- Tier A customers: choose the FASTEST feasible option; if two are equally fast, the cheaper one. Service beats cost for tier A.
- Tier B and C customers: choose the CHEAPEST feasible option; if equal cost, the faster one.

## When no option covers the shortage in time
- Tier A customers: "partial_ship_and_backorder" (ship what we have now, backorder the rest). The account manager calls the customer.
- Tier B and C customers: "reschedule_with_customer" (propose the new date).
