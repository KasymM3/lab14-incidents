# CheckoutBurnFast

This alert pages when both the five-minute and one-hour checkout burn rates exceed 14.4×. Open **ShopLab — RED** and check the checkout request rate and both burn-rate windows. If `TargetDown` is firing, restore the dependency first. If the failure is isolated to the latest payments release, coordinate a rollback and verify that new checkouts succeed.

[Queries, rollback commands and recovery checks](checkout-slo.md)
