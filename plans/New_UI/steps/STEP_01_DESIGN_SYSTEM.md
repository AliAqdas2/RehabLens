# Step 1: Design system

**Author:** Raza · **Plan:** [01 §5](../01_AUDIT_AND_DESIGN_SYSTEM.md) · **Needs:** step B
**Goal:** one place for colours, type and components, light and dark. Users see almost no change yet.

## Tasks

1. **`design/Theme.kt`:** colour tokens for light and live, and `RehabTheme(live: Boolean)`. It also sets the Material colour scheme and shapes, so dialogs, sheets and switches follow the design.
2. **`design/Type.kt`:** Inter and the styles in plan 01 §5, with tabular figures. Move the shadow helper `overCamera()` here.
3. **Move the live screen over:** replace `SessionTheme`, `SessionColors` and `SessionType` in `app/…/live/`, the replay launcher and the tests, then delete `SessionTheme.kt`.
4. **`design/Components.kt`:** `PrimaryButton`, `SecondaryButton`, `ListRow`, `Segmented`, `BottomTabs`, `Stat`, `WeekDots`, `AppDialog`, and the four tab icons as vector paths from the reference. Move `FilledButton` into it.
5. **`themes.xml` and manifest:** light window background for the app, dark for `LiveSessionActivity`.
6. **Dialogs:** use `AppDialog` for the notice and "End session?".

Don't restyle the old `LiveScreen`. It is removed in step 10.

## Tests

- New `DesignSystemTest`: one snapshot page with every component, at 390×844 and at 360×640 with 1.3× font.
- Contrast test: each text colour on its background is at least 4.5:1.
- `verifyRoborazziDebug`: existing live snapshots unchanged.
- Emulator: the app and the live session open without a wrong-coloured flash.

## Done when

- [x] Acceptance boxes in plan 01 §5 are ticked.
- [x] Component snapshots were compared with the reference's layout and CSS values.

`feat(design): add shared design system`
