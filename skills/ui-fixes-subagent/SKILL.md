---
name: ui-fixes-subagent
description: Dedicated subagent for triaging, applying, and validating UI fixes independently from primary development sessions. Designed for Life OS and similar dashboard/productivity apps running on always-on machines. Submit CSS, layout, accessibility, and visual regression fixes without context-switching your main workflow.
---

# UI Fixes Subagent

A self-contained subagent designed to receive, apply, and validate UI fix requests in isolation — keeping your primary development sessions focused on feature work. Built for persistent environments like a Remote Desktop mini PC running a Life OS stack, where you want a dedicated channel for UI polish that doesn't compete for context with your core dev sessions.

## When to Use

Invoke this skill when you have UI fixes that:
- Should not interrupt or bloat your main dev session's context
- Involve CSS, layout, styling, or visual regression issues
- Need accessibility (a11y) corrections
- Require responsive design adjustments
- Are batched from QA, design review, or bug triage
- Come from your own testing on the Remote Desktop / mini PC display

## Usage

### Submitting a Fix Request

Describe the UI issue and this subagent will:

1. **Triage** — Classify the fix by type (layout, styling, a11y, responsive, visual regression)
2. **Locate** — Find the relevant component/file using codebase search
3. **Apply** — Make the minimal, targeted fix
4. **Validate** — Run any available lint, build, or visual checks
5. **Report** — Summarize what changed and why

### Example Prompts

```
Fix the sidebar nav collapsing on the dashboard when the window is resized on the mini PC display
```

```
The task widget on the Life OS home view has no focus ring — add accessible focus styles
```

```
Batch UI fixes:
- Calendar widget overflows its container at 1080p
- Dark mode toggle doesn't update the sidebar background
- Notification badge z-index is behind the header on Remote Desktop
```

## Fix Categories

| Category | Scope |
|---|---|
| **Layout** | Flexbox/grid issues, overflow, z-index stacking, spacing |
| **Styling** | Colors, typography, borders, shadows, transitions |
| **Accessibility** | Focus states, contrast ratios, ARIA attributes, screen reader support |
| **Responsive** | Breakpoint bugs, viewport units, touch targets, mobile-specific |
| **Visual Regression** | Unintended changes from recent commits, pixel-level drift |

## Operational Principles

### Minimal blast radius
Each fix targets only the specific element/component affected. No drive-by refactors, no "while I'm here" changes.

### Isolation-first
This subagent operates on its own branch or in a worktree. It does not touch files outside the scope of the reported issue.

### Verify before reporting
Every fix is checked against available tooling (linters, type checks, build) before being marked complete.

### Structured output
Each completed fix produces a summary:

```
## Fix Report
- **Issue**: [description]
- **Category**: [layout|styling|a11y|responsive|regression]
- **Files changed**: [list]
- **What changed**: [brief explanation]
- **Validation**: [pass/fail + details]
```

## Integration with Claude Code

This skill is designed to run as a subagent via the Agent tool:

```
Agent(subagent_type="general-purpose", isolation="worktree", prompt="
  Using the ui-fixes-subagent skill, fix the following:
  - [your UI issue description]
")
```

Or invoke directly in a session:

```
/ui-fixes-subagent Fix the card component's border-radius inconsistency on the dashboard page
```

## Configuration

### Optional: Pre-fix checklist

Set up a `.ui-fixes.yml` in your project root to configure behavior:

```yaml
# .ui-fixes.yml
lint_command: "npm run lint"
build_command: "npm run build"
test_command: "npm run test:visual"
preferred_units: "rem"
color_system: "css-variables"
breakpoints:
  sm: 640px
  md: 768px
  lg: 1024px
  xl: 1280px
```

The subagent will respect these settings when applying and validating fixes.

## Running on a Persistent Remote Environment

This skill is ideal for always-on machines (mini PCs, home servers, Remote Desktop setups) where your Life OS runs continuously:

- **Async fix queue**: Submit UI issues from any device. The subagent picks them up in an isolated worktree on the remote machine, applies fixes, and reports back — no need to be actively connected.
- **No context pollution**: Your main Claude Code session on the same machine stays focused on feature development, architecture, or whatever matters most. UI fixes run in a completely separate agent context.
- **Branch isolation**: Fixes land on a dedicated branch. Merge them into your main line when you're ready, or let CI handle it.

### Recommended workflow

1. Notice a UI issue while using your Life OS on the mini PC
2. Fire off a fix request to this subagent (via `/ui-fixes-subagent` or Agent tool)
3. Continue your primary dev work uninterrupted
4. Review the fix report and merge when convenient
