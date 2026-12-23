# heuristics-nielsen

**Owner:** Expert review against Jakob Nielsen's ten usability heuristics.

**Load when:** `--evaluate`, after the walkthrough of the primary tasks.

**Does not:** Set severities ([dogfood-bar.md](dogfood-bar.md)). Does not repeat pattern rules ([interaction-patterns.md](interaction-patterns.md)) or accessibility criteria ([wcag-floor.md](wcag-floor.md)): when a finding fits there, cite that rule.

Go through the screens of the scope once per heuristic. Write a finding only for something you can point at, never for a heuristic that is "generally weak".

| # | Heuristic | Check | A violation looks like |
|---|-----------|-------|------------------------|
| 1 | Visibility of system status | After each action, can the person tell that it registered, how far it is and how it ended? Do they know where they are? | A save with no visible result; a long import without progress; no marker for the current section |
| 2 | Match between system and the real world | Are the words the ones the persona uses? Does the order follow their work? | "Entity persisted"; an enum value as a label; fields in database order |
| 3 | User control and freedom | Can they cancel, go back and undo without losing work? | A wizard without a way back; a dialog that only closes by agreeing; Back that empties the form |
| 4 | Consistency and standards | Does the same word, icon and position mean the same thing everywhere? Does it behave as on other products of this platform? | "Remove", "Delete" and "Archive" for one action; a link that looks like a button here and like text there |
| 5 | Error prevention | Is the mistake made hard before it is reported? Are risky options apart from the usual ones? | Free text where only three values work; Delete right beside Save; an end date before the start date is accepted |
| 6 | Recognition rather than recall | Is everything needed for the decision on the screen? | An id to remember from the previous page; icons without names; format rules shown only after the error |
| 7 | Flexibility and efficiency of use | Can someone who does this daily go faster, without slowing down a newcomer? | No bulk action on a list worked through every day; filters that reset on each visit |
| 8 | Aesthetic and minimalist design | Does each element help with the task of this screen? | Six equal cards above the one number that matters; help text that repeats the label |
| 9 | Help users recognize, diagnose and recover from errors | Does each error say in plain words what happened and what to do now? | "Something went wrong" with no next step; an error code alone; a message that blames the person |
| 10 | Help and documentation | Is help available where the question comes up, and short? | A link to the home page of the docs; a tour that cannot be reopened; a term explained nowhere |

## Done when

- All ten were applied to the scope, and those without a finding are named as such
- Each finding cites its number, a screen or component, and what the person experiences
