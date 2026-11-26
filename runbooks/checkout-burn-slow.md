# CheckoutBurnSlow

This alert opens a ticket when both the 30-minute and six-hour checkout burn rates exceed 6×. Use the long-window rate to estimate budget consumption and the shorter window to see whether the error rate is still elevated. Check the deploy history and correlate one failed checkout across `shop` and `payments`. Escalate if the fast-burn page fires or all checkout requests fail.

[Queries, rollback commands and recovery checks](checkout-slo.md)
