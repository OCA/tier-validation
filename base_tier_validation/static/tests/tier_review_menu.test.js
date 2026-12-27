import {Component, signal, xml} from "@odoo/owl";
import {
    MockServer,
    mountWithCleanup,
    onRpc,
    patchWithCleanup,
    serverState,
} from "@web/../tests/web_test_helpers";
import {
    RECOUNT_INTERVAL,
    TierReviewMenu,
} from "@base_tier_validation/components/tier_review_menu/tier_review_menu.esm";
import {advanceTime, animationFrame, describe, expect, test} from "@odoo/hoot";
import {defineMailModels} from "@mail/../tests/mail_test_helpers";
import {useService} from "@web/core/utils/hooks";

describe.current.tags("desktop");

defineMailModels();

test("a destroyed menu does not recount the reviews", async () => {
    onRpc("res.users", "tier_review_dashboard_action", () => false);
    onRpc("res.users", "review_user_count", () => {
        expect.step("recount");
        return [];
    });
    // The test helpers silence this call, the web client shows an error dialog.
    patchWithCleanup(useService, {
        handleCallWhenDestroyed() {
            expect.step("call of a destroyed menu");
            return super.handleCallWhenDestroyed();
        },
    });
    const menuKey = signal(1);
    class Systray extends Component {
        static components = {TierReviewMenu};
        static template = xml`<TierReviewMenu t-key="this.menuKey()"/>`;
        menuKey = menuKey;
    }
    await mountWithCleanup(Systray);
    await expect.waitForSteps(["recount"]);
    // Folding the systray of a narrow screen replaces the menu the same way.
    menuKey.set(2);
    await animationFrame();
    await expect.waitForSteps(["recount"]);

    await advanceTime(RECOUNT_INTERVAL);
    MockServer.env["bus.bus"]._sendone(
        serverState.partnerId,
        "base.tier.validation/updated",
        {}
    );
    await expect.waitForSteps(["recount"]);
});
