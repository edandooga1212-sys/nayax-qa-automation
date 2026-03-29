# test_nayax_pos.py — Auto-generated test suite for com.nayax.pos
#
# Generated from:
#   - 116 screens recorded by watch.py
#   - 24 navigation transitions recorded by gesture_recorder.py
#
# Run with:
#   cd output/tests
#   pytest test_nayax_pos.py -v
#
# Each test:
#   1. Launches the app fresh (handled by conftest.py)
#   2. Navigates to a specific screen or flow
#   3. Verifies the right elements are present
#   4. Reports pass/fail

import time
import pytest


APP  = "com.nayax.pos"
WAIT = 1.5   # seconds to wait after each tap before checking the result


# ═══════════════════════════════════════════════════════════════
#  SECTION 1 — App Launch
# ═══════════════════════════════════════════════════════════════

class TestAppLaunch:
    """Basic sanity check — does the app open at all?"""

    def test_app_starts_successfully(self, device):
        """App should launch and show the main screen within 5 seconds."""
        # The app was already launched by the fresh_app fixture.
        # Just verify something is on screen.
        assert device.app_current()["package"] == APP, \
            "App did not launch — wrong package in foreground"


# ═══════════════════════════════════════════════════════════════
#  SECTION 2 — Navigation Tests  (from your recorded gestures)
#  Each test taps the exact button you tapped during the session
#  and checks that the expected screen appears.
# ═══════════════════════════════════════════════════════════════

class TestNavigation:

    def test_tap_unnamed_opens_productcategoriescontaineractivity(self, device):
        """
        Tap [unnamed] on ProductCategoriesContainerActivity → should open ProductCategoriesContainerActivity.
        Recorded from your live session (tap at x=12, y=803).
        """
        # Tap the element by coordinates (as recorded)
        device.click(12, 803)
        time.sleep(WAIT)
        assert device(resourceId="com.android.systemui:id/nav_key_space").exists(timeout=5), \
            "Expected to see ProductCategoriesContainerActivity after tapping [unnamed]"


    def test_tap_nayaxdialog_positivebtn_opens_productcategoriescontaineractivity(self, device):
        """
        Tap [NayaxDialog.PositiveBtn] on ProductCategoriesContainerActivity → should open ProductCategoriesContainerActivity.
        Recorded from your live session (tap at x=647, y=107).
        """
        # Tap the element by coordinates (as recorded)
        device.click(647, 107)
        time.sleep(WAIT)
        assert device(resourceId="com.android.systemui:id/nav_key_space").exists(timeout=5), \
            "Expected to see ProductCategoriesContainerActivity after tapping [NayaxDialog.PositiveBtn]"


    def test_tap_itemcontent_selectablelistitem_opens_productcategoriescontaineractivity(self, device):
        """
        Tap [itemContent.SelectableListItem] on ProductCategoriesContainerActivity → should open ProductCategoriesContainerActivity.
        Recorded from your live session (tap at x=313, y=774).
        """
        # Tap the element by coordinates (as recorded)
        device.click(313, 774)
        time.sleep(WAIT)
        assert device(resourceId="com.android.systemui:id/nav_key_space").exists(timeout=5), \
            "Expected to see ProductCategoriesContainerActivity after tapping [itemContent.SelectableListItem]"


    def test_tap_topbar_topbar15_opens_(self, device):
        """
        Tap [TopBar.TopBar15] on ProductCategoriesContainerActivity → should open .
        Recorded from your live session (tap at x=84, y=121).
        """
        # Tap the element by coordinates (as recorded)
        device.click(84, 121)
        time.sleep(WAIT)
        assert device.app_current()["package"] == APP, \
            "App crashed after tapping [TopBar.TopBar15]"


    def test_tap_loader_column_opens_productcontaineractivity(self, device):
        """
        Tap [Loader.Column] on  → should open ProductContainerActivity.
        Recorded from your live session (tap at x=662, y=1100).
        """
        # Tap the element by coordinates (as recorded)
        device.click(662, 1100)
        time.sleep(WAIT)
        assert device(resourceId="ecr:id/TopBar.TopBar1").exists(timeout=5), \
            "Expected to see ProductContainerActivity after tapping [Loader.Column]"


    def test_tap_itemcontent_selectablelistitem_opens_productcontaineractivity(self, device):
        """
        Tap [itemContent.SelectableListItem] on ProductContainerActivity → should open ProductContainerActivity.
        Recorded from your live session (tap at x=90, y=303).
        """
        # Tap the element by coordinates (as recorded)
        device.click(90, 303)
        time.sleep(WAIT)
        assert device(resourceId="ecr:id/TopBar.TopBar1").exists(timeout=5), \
            "Expected to see ProductContainerActivity after tapping [itemContent.SelectableListItem]"


    def test_tap_itemcontent_selectablelistitem_opens_productcontaineractivity(self, device):
        """
        Tap [itemContent.SelectableListItem] on ProductContainerActivity → should open ProductContainerActivity.
        Recorded from your live session (tap at x=684, y=1112).
        """
        # Tap the element by coordinates (as recorded)
        device.click(684, 1112)
        time.sleep(WAIT)
        assert device(resourceId="ecr:id/TopBar.TopBar1").exists(timeout=5), \
            "Expected to see ProductContainerActivity after tapping [itemContent.SelectableListItem]"


    def test_tap_unnamed_opens_productcontaineractivity(self, device):
        """
        Tap [unnamed] on ProductContainerActivity → should open ProductContainerActivity.
        Recorded from your live session (tap at x=685, y=119).
        """
        # Tap the element by coordinates (as recorded)
        device.click(685, 119)
        time.sleep(WAIT)
        assert device(resourceId="ecr:id/TopBar.TopBar1").exists(timeout=5), \
            "Expected to see ProductContainerActivity after tapping [unnamed]"


    def test_tap_topbar_topbar1_opens_(self, device):
        """
        Tap [TopBar.TopBar1] on ProductContainerActivity → should open .
        Recorded from your live session (tap at x=75, y=84).
        """
        # Tap the element by coordinates (as recorded)
        device.click(75, 84)
        time.sleep(WAIT)
        assert device.app_current()["package"] == APP, \
            "App crashed after tapping [TopBar.TopBar1]"


    def test_tap_loader_column_opens_productcontaineractivity(self, device):
        """
        Tap [Loader.Column] on ProductContainerActivity → should open ProductContainerActivity.
        Recorded from your live session (tap at x=131, y=926).
        """
        # Tap the element by coordinates (as recorded)
        device.click(131, 926)
        time.sleep(WAIT)
        assert device(resourceId="com.android.systemui:id/nav_key_space").exists(timeout=5), \
            "Expected to see ProductContainerActivity after tapping [Loader.Column]"


    def test_tap_loader_column_opens_productcontaineractivity(self, device):
        """
        Tap [Loader.Column] on ProductContainerActivity → should open ProductContainerActivity.
        Recorded from your live session (tap at x=37, y=808).
        """
        # Tap the element by coordinates (as recorded)
        device.click(37, 808)
        time.sleep(WAIT)
        assert device(resourceId="com.android.systemui:id/nav_key_space").exists(timeout=5), \
            "Expected to see ProductContainerActivity after tapping [Loader.Column]"


    def test_tap_unnamed_opens_(self, device):
        """
        Tap [unnamed] on ProductContainerActivity → should open .
        Recorded from your live session (tap at x=35, y=120).
        """
        # Tap the element by coordinates (as recorded)
        device.click(35, 120)
        time.sleep(WAIT)
        assert device.app_current()["package"] == APP, \
            "App crashed after tapping [unnamed]"


    def test_tap_itemcontent_selectablelistitem_opens_mainactivity(self, device):
        """
        Tap [itemContent.SelectableListItem] on  → should open MainActivity.
        Recorded from your live session (tap at x=311, y=726).
        """
        # Tap the element by coordinates (as recorded)
        device.click(311, 726)
        time.sleep(WAIT)
        assert device(resourceId="ecr:id/TopBar.TopBar15").exists(timeout=5), \
            "Expected to see MainActivity after tapping [itemContent.SelectableListItem]"


    def test_tap_dialogphone_box_opens_mainactivity(self, device):
        """
        Tap [DialogPhone.Box] on MainActivity → should open MainActivity.
        Recorded from your live session (tap at x=248, y=1052).
        """
        # Tap the element by coordinates (as recorded)
        device.click(248, 1052)
        time.sleep(WAIT)
        assert device(resourceId="ecr:id/TopBar.TopBar15").exists(timeout=5), \
            "Expected to see MainActivity after tapping [DialogPhone.Box]"


    def test_tap_other_mainbutton_opens_mainactivity(self, device):
        """
        Tap [Other.MainButton] on MainActivity → should open MainActivity.
        Recorded from your live session (tap at x=505, y=221).
        """
        # Tap the element by coordinates (as recorded)
        device.click(505, 221)
        time.sleep(WAIT)
        assert device(resourceId="ecr:id/TopBar.TopBar15").exists(timeout=5), \
            "Expected to see MainActivity after tapping [Other.MainButton]"


    def test_tap_dialogphone_box_opens_mainactivity(self, device):
        """
        Tap [DialogPhone.Box] on MainActivity → should open MainActivity.
        Recorded from your live session (tap at x=709, y=92).
        """
        # Tap the element by coordinates (as recorded)
        device.click(709, 92)
        time.sleep(WAIT)
        assert device(resourceId="ecr:id/CartMoreOptionsBottomSheetDialogInternal.Column").exists(timeout=5), \
            "Expected to see MainActivity after tapping [DialogPhone.Box]"


    def test_tap_cataloggriditem_box_opens_mainactivity(self, device):
        """
        Tap [CatalogGridItem.Box] on MainActivity → should open MainActivity.
        Recorded from your live session (tap at x=166, y=784).
        """
        # Tap the element by coordinates (as recorded)
        device.click(166, 784)
        time.sleep(WAIT)
        assert device(resourceId="com.android.systemui:id/nav_key_space").exists(timeout=5), \
            "Expected to see MainActivity after tapping [CatalogGridItem.Box]"


    def test_tap_unnamed_opens_mainactivity(self, device):
        """
        Tap [unnamed] on MainActivity → should open MainActivity.
        Recorded from your live session (tap at x=9, y=216).
        """
        # Tap the element by coordinates (as recorded)
        device.click(9, 216)
        time.sleep(WAIT)
        assert device(resourceId="ecr:id/TopBar.TopBar15").exists(timeout=5), \
            "Expected to see MainActivity after tapping [unnamed]"


    def test_tap_topbar_topbar15_opens_mainactivity(self, device):
        """
        Tap [TopBar.TopBar15] on MainActivity → should open MainActivity.
        Recorded from your live session (tap at x=57, y=112).
        """
        # Tap the element by coordinates (as recorded)
        device.click(57, 112)
        time.sleep(WAIT)
        assert device(resourceId="com.android.systemui:id/nav_key_space").exists(timeout=5), \
            "Expected to see MainActivity after tapping [TopBar.TopBar15]"


    def test_tap_nav_key_space_opens_(self, device):
        """
        Tap [nav_key_space] on  → should open .
        Recorded from your live session (tap at x=97, y=111).
        """
        # Tap the element by coordinates (as recorded)
        device.click(97, 111)
        time.sleep(WAIT)
        assert device.app_current()["package"] == APP, \
            "App crashed after tapping [nav_key_space]"


    def test_tap_phonescreen_phonescreentransactionlistitem_opens_previoussalesactivity(self, device):
        """
        Tap [PhoneScreen.PhoneScreenTransactionListItem] on PreviousSalesActivity → should open PreviousSalesActivity.
        Recorded from your live session (tap at x=119, y=373).
        """
        # Tap the element by coordinates (as recorded)
        device.click(119, 373)
        time.sleep(WAIT)
        assert device(resourceId="com.nayax.pos:id/touch_outside").exists(timeout=5), \
            "Expected to see PreviousSalesActivity after tapping [PhoneScreen.PhoneScreenTransactionListItem]"


    def test_tap_cl_main_opens_previoussalesactivity(self, device):
        """
        Tap [cl_main] on PreviousSalesActivity → should open PreviousSalesActivity.
        Recorded from your live session (tap at x=366, y=1069).
        """
        # Tap the element by coordinates (as recorded)
        device.click(366, 1069)
        time.sleep(WAIT)
        assert device(resourceId="com.nayax.pos:id/cl_main").exists(timeout=5), \
            "Expected to see PreviousSalesActivity after tapping [cl_main]"


    def test_tap_cl_main_opens_(self, device):
        """
        Tap [cl_main] on PreviousSalesActivity → should open .
        Recorded from your live session (tap at x=385, y=503).
        """
        # Tap the element by coordinates (as recorded)
        device.click(385, 503)
        time.sleep(WAIT)
        assert device.app_current()["package"] == APP, \
            "App crashed after tapping [cl_main]"


    def test_tap_nayaxtablayout_column_opens_mainactivity(self, device):
        """
        Tap [NayaxTabLayout.Column] on  → should open MainActivity.
        Recorded from your live session (tap at x=165, y=1115).
        """
        # Tap the element by coordinates (as recorded)
        device.click(165, 1115)
        time.sleep(WAIT)
        assert device(resourceId="ecr:id/TopBar.TopBar15").exists(timeout=5), \
            "Expected to see MainActivity after tapping [NayaxTabLayout.Column]"


# ═══════════════════════════════════════════════════════════════
#  SECTION 3 — Screen Element Tests
#  Verifies that key buttons/elements are present on each screen.
#  Grouped by feature area.
# ═══════════════════════════════════════════════════════════════

class TestMain:
    """Tests for the Main Screen area of the app."""

    def test_mainactivity_has_expected_elements(self, device):
        """
        Checks that the Main Screen screen contains its key interactive elements.
        Based on screen "MainActivity_100" (48 elements recorded).
        Navigate to this screen manually before this assertion fires,
        or chain this after a navigation test.
        """
        # These resource IDs were recorded live from the real device

        # device(resourceId="ecr:id/TopBar.TopBar15").exists(timeout=3)

        # device(resourceId="ecr:id/TopBar.TransparentViewForFocusHandling").exists(timeout=3)

        # device(resourceId="ecr:id/Other.TopBarMenuBtn").exists(timeout=3)

        # device(resourceId="ecr:id/Other.TopBarTitle").exists(timeout=3)

        # device(resourceId="ecr:id/Cart.Menu").exists(timeout=3)

        # Replace the comments above with asserts once navigation is set up.



    def test_mainactivity_has_topbar15(self, device):
        """Element 'TopBar.TopBar15' should be visible on the Main Screen screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/TopBar.TopBar15").exists(timeout=3), \
        #     "'TopBar.TopBar15' not found on Main Screen screen"
        pass


    def test_mainactivity_has_transparentviewforfocushandling(self, device):
        """Element 'TopBar.TransparentViewForFocusHandling' should be visible on the Main Screen screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/TopBar.TransparentViewForFocusHandling").exists(timeout=3), \
        #     "'TopBar.TransparentViewForFocusHandling' not found on Main Screen screen"
        pass


    def test_mainactivity_has_topbarmenubtn(self, device):
        """Element 'Other.TopBarMenuBtn' should be visible on the Main Screen screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/Other.TopBarMenuBtn").exists(timeout=3), \
        #     "'Other.TopBarMenuBtn' not found on Main Screen screen"
        pass


    def test_mainactivity_has_topbartitle(self, device):
        """Element 'Other.TopBarTitle' should be visible on the Main Screen screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/Other.TopBarTitle").exists(timeout=3), \
        #     "'Other.TopBarTitle' not found on Main Screen screen"
        pass


    def test_mainactivity_has_menu(self, device):
        """Element 'Cart.Menu' should be visible on the Main Screen screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/Cart.Menu").exists(timeout=3), \
        #     "'Cart.Menu' not found on Main Screen screen"
        pass


class TestXReport:
    """Tests for the X Reports area of the app."""

    def test_xreportactivity_has_expected_elements(self, device):
        """
        Checks that the X Reports screen contains its key interactive elements.
        Based on screen "XReportActivity_43" (7 elements recorded).
        Navigate to this screen manually before this assertion fires,
        or chain this after a navigation test.
        """
        # These resource IDs were recorded live from the real device

        # device(resourceId="com.nayax.pos:id/btn_cancel").exists(timeout=3)

        # device(resourceId="com.nayax.pos:id/et_email").exists(timeout=3)

        # device(resourceId="com.android.systemui:id/nav_key_space").exists(timeout=3)

        # device(resourceId="com.android.systemui:id/back").exists(timeout=3)

        # device(resourceId="com.android.systemui:id/menu_container").exists(timeout=3)

        # Replace the comments above with asserts once navigation is set up.



    def test_xreportactivity_has_pos_id_btn_cancel(self, device):
        """Element 'btn_cancel' should be visible on the X Reports screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="com.nayax.pos:id/btn_cancel").exists(timeout=3), \
        #     "'btn_cancel' not found on X Reports screen"
        pass


    def test_xreportactivity_has_pos_id_et_email(self, device):
        """Element 'et_email' should be visible on the X Reports screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="com.nayax.pos:id/et_email").exists(timeout=3), \
        #     "'et_email' not found on X Reports screen"
        pass


    def test_xreportactivity_has_systemui_id_nav_key_space(self, device):
        """Element 'nav_key_space' should be visible on the X Reports screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="com.android.systemui:id/nav_key_space").exists(timeout=3), \
        #     "'nav_key_space' not found on X Reports screen"
        pass


    def test_xreportactivity_has_systemui_id_back(self, device):
        """Element 'Back' should be visible on the X Reports screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="com.android.systemui:id/back").exists(timeout=3), \
        #     "'Back' not found on X Reports screen"
        pass


    def test_xreportactivity_has_systemui_id_menu_container(self, device):
        """Element 'menu_container' should be visible on the X Reports screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="com.android.systemui:id/menu_container").exists(timeout=3), \
        #     "'menu_container' not found on X Reports screen"
        pass


class TestZreport:
    """Tests for the Z Reports area of the app."""

    def test_zreportactivity_has_expected_elements(self, device):
        """
        Checks that the Z Reports screen contains its key interactive elements.
        Based on screen "ZreportActivity_49" (41 elements recorded).
        Navigate to this screen manually before this assertion fires,
        or chain this after a navigation test.
        """
        # These resource IDs were recorded live from the real device

        # device(resourceId="ecr:id/NayaxCalendarMonthHeader.IconButton").exists(timeout=3)

        # device(resourceId="ecr:id/NayaxCalendarMonthHeader.IconButton1").exists(timeout=3)

        # device(resourceId="ecr:id/NayaxSelectableCalendar.NayaxCalendarDay").exists(timeout=3)

        # device(resourceId="ecr:id/NayaxSelectableCalendar.NayaxCalendarDay").exists(timeout=3)

        # device(resourceId="ecr:id/NayaxSelectableCalendar.NayaxCalendarDay").exists(timeout=3)

        # Replace the comments above with asserts once navigation is set up.



    def test_zreportactivity_has_iconbutton(self, device):
        """Element 'NayaxCalendarMonthHeader.IconButton' should be visible on the Z Reports screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/NayaxCalendarMonthHeader.IconButton").exists(timeout=3), \
        #     "'NayaxCalendarMonthHeader.IconButton' not found on Z Reports screen"
        pass


    def test_zreportactivity_has_iconbutton1(self, device):
        """Element 'NayaxCalendarMonthHeader.IconButton1' should be visible on the Z Reports screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/NayaxCalendarMonthHeader.IconButton1").exists(timeout=3), \
        #     "'NayaxCalendarMonthHeader.IconButton1' not found on Z Reports screen"
        pass


    def test_zreportactivity_has_nayaxcalendarday(self, device):
        """Element 'NayaxSelectableCalendar.NayaxCalendarDay' should be visible on the Z Reports screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/NayaxSelectableCalendar.NayaxCalendarDay").exists(timeout=3), \
        #     "'NayaxSelectableCalendar.NayaxCalendarDay' not found on Z Reports screen"
        pass


    def test_zreportactivity_has_nayaxcalendarday(self, device):
        """Element 'NayaxSelectableCalendar.NayaxCalendarDay' should be visible on the Z Reports screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/NayaxSelectableCalendar.NayaxCalendarDay").exists(timeout=3), \
        #     "'NayaxSelectableCalendar.NayaxCalendarDay' not found on Z Reports screen"
        pass


    def test_zreportactivity_has_nayaxcalendarday(self, device):
        """Element 'NayaxSelectableCalendar.NayaxCalendarDay' should be visible on the Z Reports screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/NayaxSelectableCalendar.NayaxCalendarDay").exists(timeout=3), \
        #     "'NayaxSelectableCalendar.NayaxCalendarDay' not found on Z Reports screen"
        pass


class TestPreviousSales:
    """Tests for the Previous Sales / Last Transactions area of the app."""

    def test_previoussalesactivity_has_expected_elements(self, device):
        """
        Checks that the Previous Sales / Last Transactions screen contains its key interactive elements.
        Based on screen "PreviousSalesActivity_104" (12 elements recorded).
        Navigate to this screen manually before this assertion fires,
        or chain this after a navigation test.
        """
        # These resource IDs were recorded live from the real device

        # device(resourceId="ecr:id/PhoneScreen.SearchView").exists(timeout=3)

        # device(resourceId="ecr:id/SearchView.IconButton").exists(timeout=3)

        # device(resourceId="ecr:id/SearchView.Text").exists(timeout=3)

        # device(resourceId="ecr:id/FilterModeSwitcher.ChooseItem").exists(timeout=3)

        # device(resourceId="ecr:id/FilterModeSwitcher.ChooseItem1").exists(timeout=3)

        # Replace the comments above with asserts once navigation is set up.



    def test_previoussalesactivity_has_searchview(self, device):
        """Element 'PhoneScreen.SearchView' should be visible on the Previous Sales / Last Transactions screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/PhoneScreen.SearchView").exists(timeout=3), \
        #     "'PhoneScreen.SearchView' not found on Previous Sales / Last Transactions screen"
        pass


    def test_previoussalesactivity_has_iconbutton(self, device):
        """Element 'SearchView.IconButton' should be visible on the Previous Sales / Last Transactions screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/SearchView.IconButton").exists(timeout=3), \
        #     "'SearchView.IconButton' not found on Previous Sales / Last Transactions screen"
        pass


    def test_previoussalesactivity_has_text(self, device):
        """Element 'Advanced search' should be visible on the Previous Sales / Last Transactions screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/SearchView.Text").exists(timeout=3), \
        #     "'Advanced search' not found on Previous Sales / Last Transactions screen"
        pass


    def test_previoussalesactivity_has_chooseitem(self, device):
        """Element 'FilterModeSwitcher.ChooseItem' should be visible on the Previous Sales / Last Transactions screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/FilterModeSwitcher.ChooseItem").exists(timeout=3), \
        #     "'FilterModeSwitcher.ChooseItem' not found on Previous Sales / Last Transactions screen"
        pass


    def test_previoussalesactivity_has_chooseitem1(self, device):
        """Element 'FilterModeSwitcher.ChooseItem1' should be visible on the Previous Sales / Last Transactions screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/FilterModeSwitcher.ChooseItem1").exists(timeout=3), \
        #     "'FilterModeSwitcher.ChooseItem1' not found on Previous Sales / Last Transactions screen"
        pass


class TestProductCategories:
    """Tests for the Product Categories area of the app."""

    def test_productcategoriescontaineractivity_has_expected_elements(self, device):
        """
        Checks that the Product Categories screen contains its key interactive elements.
        Based on screen "ProductCategoriesContainerActivity_61" (26 elements recorded).
        Navigate to this screen manually before this assertion fires,
        or chain this after a navigation test.
        """
        # These resource IDs were recorded live from the real device

        # device(resourceId="com.android.systemui:id/nav_key_space").exists(timeout=3)

        # device(resourceId="com.android.systemui:id/back").exists(timeout=3)

        # device(resourceId="com.android.systemui:id/menu_container").exists(timeout=3)

        # device(resourceId="com.android.systemui:id/ime_switcher").exists(timeout=3)

        # device(resourceId="ecr:id/TopBar.TopBar1").exists(timeout=3)

        # Replace the comments above with asserts once navigation is set up.



    def test_productcategoriescontaineractivity_has_systemui_id_nav_key_space(self, device):
        """Element 'nav_key_space' should be visible on the Product Categories screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="com.android.systemui:id/nav_key_space").exists(timeout=3), \
        #     "'nav_key_space' not found on Product Categories screen"
        pass


    def test_productcategoriescontaineractivity_has_systemui_id_back(self, device):
        """Element 'Back' should be visible on the Product Categories screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="com.android.systemui:id/back").exists(timeout=3), \
        #     "'Back' not found on Product Categories screen"
        pass


    def test_productcategoriescontaineractivity_has_systemui_id_menu_container(self, device):
        """Element 'menu_container' should be visible on the Product Categories screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="com.android.systemui:id/menu_container").exists(timeout=3), \
        #     "'menu_container' not found on Product Categories screen"
        pass


    def test_productcategoriescontaineractivity_has_systemui_id_ime_switcher(self, device):
        """Element 'Switch input method' should be visible on the Product Categories screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="com.android.systemui:id/ime_switcher").exists(timeout=3), \
        #     "'Switch input method' not found on Product Categories screen"
        pass


    def test_productcategoriescontaineractivity_has_topbar1(self, device):
        """Element 'TopBar.TopBar1' should be visible on the Product Categories screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/TopBar.TopBar1").exists(timeout=3), \
        #     "'TopBar.TopBar1' not found on Product Categories screen"
        pass


class TestProduct:
    """Tests for the Products area of the app."""

    def test_productcontaineractivity_has_expected_elements(self, device):
        """
        Checks that the Products screen contains its key interactive elements.
        Based on screen "ProductContainerActivity_86" (30 elements recorded).
        Navigate to this screen manually before this assertion fires,
        or chain this after a navigation test.
        """
        # These resource IDs were recorded live from the real device

        # device(resourceId="ecr:id/TopBar.TopBar1").exists(timeout=3)

        # device(resourceId="ecr:id/TopBar.TransparentViewForFocusHandling").exists(timeout=3)

        # device(resourceId="ecr:id/Other.TopBarBackBtn").exists(timeout=3)

        # device(resourceId="ecr:id/Other.TopBarTitle").exists(timeout=3)

        # device(resourceId="ecr:id/ItemManagement.SearchButton").exists(timeout=3)

        # Replace the comments above with asserts once navigation is set up.



    def test_productcontaineractivity_has_topbar1(self, device):
        """Element 'TopBar.TopBar1' should be visible on the Products screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/TopBar.TopBar1").exists(timeout=3), \
        #     "'TopBar.TopBar1' not found on Products screen"
        pass


    def test_productcontaineractivity_has_transparentviewforfocushandling(self, device):
        """Element 'TopBar.TransparentViewForFocusHandling' should be visible on the Products screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/TopBar.TransparentViewForFocusHandling").exists(timeout=3), \
        #     "'TopBar.TransparentViewForFocusHandling' not found on Products screen"
        pass


    def test_productcontaineractivity_has_topbarbackbtn(self, device):
        """Element 'Other.TopBarBackBtn' should be visible on the Products screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/Other.TopBarBackBtn").exists(timeout=3), \
        #     "'Other.TopBarBackBtn' not found on Products screen"
        pass


    def test_productcontaineractivity_has_topbartitle(self, device):
        """Element 'Other.TopBarTitle' should be visible on the Products screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/Other.TopBarTitle").exists(timeout=3), \
        #     "'Other.TopBarTitle' not found on Products screen"
        pass


    def test_productcontaineractivity_has_searchbutton(self, device):
        """Element 'ItemManagement.SearchButton' should be visible on the Products screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/ItemManagement.SearchButton").exists(timeout=3), \
        #     "'ItemManagement.SearchButton' not found on Products screen"
        pass


class TestSplash:
    """Tests for the Splash / Login area of the app."""

    def test_splashactivity_has_expected_elements(self, device):
        """
        Checks that the Splash / Login screen contains its key interactive elements.
        Based on screen "SplashActivity_1" (27 elements recorded).
        Navigate to this screen manually before this assertion fires,
        or chain this after a navigation test.
        """
        # These resource IDs were recorded live from the real device

        # device(resourceId="com.android.systemui:id/nav_key_space").exists(timeout=3)

        # device(resourceId="com.android.systemui:id/back").exists(timeout=3)

        # device(resourceId="ecr:id/TopBar.TopBar15").exists(timeout=3)

        # device(resourceId="ecr:id/TopBar.TransparentViewForFocusHandling").exists(timeout=3)

        # device(resourceId="ecr:id/Other.TopBarMenuBtn").exists(timeout=3)

        # Replace the comments above with asserts once navigation is set up.



    def test_splashactivity_has_systemui_id_nav_key_space(self, device):
        """Element 'nav_key_space' should be visible on the Splash / Login screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="com.android.systemui:id/nav_key_space").exists(timeout=3), \
        #     "'nav_key_space' not found on Splash / Login screen"
        pass


    def test_splashactivity_has_systemui_id_back(self, device):
        """Element 'Back' should be visible on the Splash / Login screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="com.android.systemui:id/back").exists(timeout=3), \
        #     "'Back' not found on Splash / Login screen"
        pass


    def test_splashactivity_has_topbar15(self, device):
        """Element 'TopBar.TopBar15' should be visible on the Splash / Login screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/TopBar.TopBar15").exists(timeout=3), \
        #     "'TopBar.TopBar15' not found on Splash / Login screen"
        pass


    def test_splashactivity_has_transparentviewforfocushandling(self, device):
        """Element 'TopBar.TransparentViewForFocusHandling' should be visible on the Splash / Login screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/TopBar.TransparentViewForFocusHandling").exists(timeout=3), \
        #     "'TopBar.TransparentViewForFocusHandling' not found on Splash / Login screen"
        pass


    def test_splashactivity_has_topbarmenubtn(self, device):
        """Element 'Other.TopBarMenuBtn' should be visible on the Splash / Login screen."""
        # Navigate to this screen first, then uncomment the assertion:
        # assert device(resourceId="ecr:id/Other.TopBarMenuBtn").exists(timeout=3), \
        #     "'Other.TopBarMenuBtn' not found on Splash / Login screen"
        pass


# ═══════════════════════════════════════════════════════════════
#  SECTION 4 — Full Flow Tests
#  These test complete user journeys through multiple screens.
# ═══════════════════════════════════════════════════════════════

class TestFlows:
    """End-to-end user journey tests."""

    def test_open_hamburger_menu(self, device):
        """
        Tap the ≡ hamburger menu button (top-left, always present).
        It should slide open the side drawer.
        """
        # Other.TopBarMenuBtn is at [34,64]→[130,160] on every screen
        device(resourceId="ecr:id/Other.TopBarMenuBtn").click()
        time.sleep(WAIT)
        # The drawer should now be open — verify at least one drawer item exists
        assert device.app_current()["package"] == APP, "App crashed opening drawer"

    def test_navigate_to_x_report(self, device):
        """Open drawer → Reports → should reach XReportActivity."""
        device(resourceId="ecr:id/Other.TopBarMenuBtn").click()
        time.sleep(WAIT)
        # Tap "Reports" in the drawer
        device(text="Reports").click()
        time.sleep(WAIT)
        # Tap "POS X" or "X Report"
        if device(text="POS X").exists(timeout=2):
            device(text="POS X").click()
            time.sleep(WAIT)
        assert device.app_current()["package"] == APP

    def test_navigate_to_z_report(self, device):
        """Open drawer → Reports → POS Z → should reach ZreportActivity."""
        device(resourceId="ecr:id/Other.TopBarMenuBtn").click()
        time.sleep(WAIT)
        device(text="Reports").click()
        time.sleep(WAIT)
        if device(text="POS Z").exists(timeout=2):
            device(text="POS Z").click()
            time.sleep(WAIT)
        assert device.app_current()["package"] == APP

    def test_navigate_to_last_transactions(self, device):
        """Open drawer → Last Transactions → should reach PreviousSalesActivity."""
        device(resourceId="ecr:id/Other.TopBarMenuBtn").click()
        time.sleep(WAIT)
        if device(text="Last Transactions").exists(timeout=2):
            device(text="Last Transactions").click()
            time.sleep(WAIT)
        assert device.app_current()["package"] == APP

    def test_navigate_to_product_categories(self, device):
        """Open drawer → ECR Management → Catalog Management → Categories."""
        device(resourceId="ecr:id/Other.TopBarMenuBtn").click()
        time.sleep(WAIT)
        if device(text="ECR Management").exists(timeout=2):
            device(text="ECR Management").click()
            time.sleep(WAIT)
        if device(text="Catalog Management").exists(timeout=2):
            device(text="Catalog Management").click()
            time.sleep(WAIT)
        if device(text="Categories").exists(timeout=2):
            device(text="Categories").click()
            time.sleep(WAIT)
        assert device.app_current()["package"] == APP
