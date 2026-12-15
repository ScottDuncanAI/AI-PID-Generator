# Lines (LIN)

Each line number is a contract. It fixes the pipe's size, the fluid it carries and its piping class, which sets the material, the pressure rating and the allowed valves. The line number has to stay true for the whole run. Wherever the size or the class changes, the drawing has to show the fitting that makes the change.

### LIN-01 Every line has complete, valid data
- **Rule:** Every line has a size, a service code, a sequence number and a piping class (spec), and all of them are defined in the profile. It also has an insulation code if it is insulated or traced.
- **Why:** Many documents take the line number from the P&ID:
  - the line list
  - the isometrics
  - the material take-off
  - the hydrotest packs
  
  A gap or an unknown class on the P&ID becomes a gap or an unknown class in all of them.
- **Applies when:** Every line.
- **Exceptions:** None. Put an unknown class on HOLD in the model.
- **Check:** auto.

### LIN-02 Every line starts and ends somewhere real
- **Rule:** Each end of a line is one of these:
  - an equipment nozzle that exists
  - a tee on another line
  - the third port (C) of a three-way valve on another line (`tee:` and the valve's id)
  - a battery limit (`bl:`)
  - a utility header (`utility:`)
  - an open end with a stated destination (`open:`), such as an atmospheric vent or a drain hub

  The third port of every three-way valve has one line on it: the mixing or diverting line.
- **Why:** A dangling line is either a drafting error or a process connection that nobody has designed. So is an open port on a three-way valve.
- **Applies when:** Every line.
- **Exceptions:** None.
- **Check:** auto.

### LIN-03 Line numbers are unique
- **Rule:** No two lines share a number. The number changes at every branch, at every piece of equipment and at every spec break, depending on the owner's convention.
- **Why:** The line list holds one row per number, so two lines with one number make that row wrong.
- **Applies when:** Every line.
- **Exceptions:** None.
- **Check:** auto.

### LIN-04 A spec break wherever the piping class changes
- **Rule:** Wherever the class changes, draw the spec break symbol with both class names on it. That happens:
  - along a line
  - where a branch with a different class tees in
  - where a line ends on a tee of another class
- **Why:** The class change has to sit at a definite flange or valve. If it does not, nobody knows which flange rating, gasket or bolting goes where. The higher-rated side also has to extend through the isolation valve that holds it back.
- **Applies when:** Classes differ along a line or at a tee.
- **Exceptions:** None.
- **Check:** auto.

### LIN-05 A reducer wherever the size changes
- **Rule:** Wherever an inline item is a different size from the line around it, show a reducer or expander on each side of it, with both sizes. Inline items include control valves, flow meters, strainers and relief valves.
- **Why:** The reducer is real pipe. The material take-off and the pressure drop both depend on it. At pump suctions, its type also matters (PMP-06).
- **Applies when:** The item has a different size from the current line size.
- **Exceptions:** None.
- **Check:** auto.

### LIN-06 Flow direction and routing notes
- **Rule:**
  - Show a flow arrow on every line at sheet entries and exits, after branches, and on long runs.
  - Add routing notes wherever the design depends on routing, for example:
    - SLOPE 1:100
    - NO POCKETS
    - FREE DRAINING
    - GRAVITY FLOW
    - straight-run requirements
- **Why:** Piping designers lay out the pipe from the P&ID, and the P&ID is the only place these requirements are written down.
- **Check:** review.
