# Puck · Records

Grades of Puck's design work, in the same format as `calibration/grades/`. The agent grades first and
blind. Ty then grades without seeing the agent's file and adds it beside it (`*-ty.yml`).

## Results

| Item | Dim | Agent | Ty | Agent confidence | Within ±1 | Agent − Ty |
|---|---|---|---|---|---|---|
| schematic rev A | `FN` | 3 | 2 | 55 % | yes | **+1** |
| schematic rev A | `RD` | 4 | 4.5 | 50 % | yes | −0.5 |

- **`FN` bias +1 is a policy failure** ([bias policy](../../../rubric/README.md#bias-policy)): the agent
  graded its own function too kindly. Ty's reason: the board has no battery holder on the drawing or
  the BOM, only a cell symbol (BT1) whose footprint happens to be the Keystone 3034. Lesson
  [L-007](../../../calibration/lessons.md#l-007-draw-the-part-that-goes-on-the-board-not-the-thing-the-user-inserts).
- **`RD`** agreed. Ty's one note became
  [L-008](../../../calibration/lessons.md#l-008-optional-belongs-in-the-bom-not-the-block-title).
- Not blind: Ty's file started from a copy of the agent's, and the agent's grades were in chat. Count it,
  but treat the agreement as weaker evidence than round 1.
- Ty grades `RD` 4.5. The scale is whole numbers; `calibration.py` takes it as is.
