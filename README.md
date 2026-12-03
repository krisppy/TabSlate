![TabSlate Banner](assets/tabslate-banner.jpg)

# TabSlate — Click-and-Drag N-Panel Tab Organizer for Blender

**TabSlate** (`v1.0.3`) is a lightweight, zero-dependency Blender (`4.2 LTS` – `5.3+`) extension that lets you organize 3D Viewport N-panel add-on tabs with live **click-and-drag** reordering.

> **Support Development ($3+ on Gumroad):** TabSlate is open-source (GPL-3.0). If it saves you time in Blender, please consider picking it up for **$3+ on [Gumroad](https://pkrisppy.gumroad.com/l/hsgqag)** — every purchase directly helps support ongoing maintenance and new free 3D tools.

## Key Features

- **Click-and-Drag Reordering:** Click the **TabSlate** icon in the 3D Viewport header to open the floating **Cinema Slate** organizer right beside your N-panel, drag any tab up or down, and release to lock its position.
- **Persistent Order & New Add-ons at Bottom:** Your saved tab order stays locked across restarts and add-on updates; newly installed add-ons automatically append to the bottom until you drag them where you want.
- **Hide / Show Without Disabling:** Toggle visibility (`ON` / `OFF`) on any add-on tab without uninstalling or disabling the add-on.
- **Zero N-Panel Clutter:** Lives in the **3D Viewport Header** and **Add-on Preferences** — never adds another tab to your sidebar.
- **Safe by Design:** Automatically excludes Blender's built-in `Item`, `Tool`, `View`, `Edit`, and `Misc` tabs (plus native `bl_ui` sub-panels), preserves `bl_parent_id` parent-before-child hierarchy and `bl_order`, and includes 1-click **Reset / Restore Defaults**.

<p align="center">
  <img src="assets/tabslate-config-panel.png" alt="TabSlate Click-and-Drag Panel" width="320">
</p>

## Installation

1. Download `tabslate-v1.0.3.zip` from [Gumroad](https://pkrisppy.gumroad.com/l/hsgqag) or [GitHub Releases](https://github.com/krisppy/TabSlate/releases).
2. In Blender (`4.2+`), go to **Edit → Preferences → Get Extensions** (or **Add-ons → Install from Disk...**).
3. Select `tabslate-v1.0.3.zip` and enable **TabSlate**.
4. Click the **TabSlate** icon in the 3D Viewport header to drag-reorder or hide tabs.

## Community & Support

- **Support the project:** [TabSlate on Gumroad ($3+)](https://pkrisppy.gumroad.com/l/hsgqag)
- **Questions & showcase:** [GitHub Discussions](https://github.com/krisppy/TabSlate/discussions)
- **Bug reports & feature requests:** [Open an Issue](https://github.com/krisppy/TabSlate/issues/new/choose)

## License

GPL-3.0-or-later — see [LICENSE](LICENSE).
