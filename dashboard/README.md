# RingTrace AI · Analyst console

From the project root run `python3.11 -B -m dashboard.server` and visit **http://127.0.0.1:8765/**. Use `--port 8770` if the default is occupied. Stop with Ctrl+C. Keep the server on loopback. The project uses local HTML, CSS, JavaScript, SVG and the Python standard library.

## Thirty-second judge walkthrough

1. Open **Investigations** with Synthetic cases. RT-001 has eight applications requesting ₹87,000 in total. Select the payout node to see the common account. This amount is requested credit, not estimated loss.
2. Select Rahul Kumar, then **At decision**. The score is 0.00. No earlier qualifying link existed. Switch back to **Ring view** and select Neha Mishra. Her score is 0.94, with seven earlier payout links. The first score stays unchanged.
3. Filter for **No alerts**. A cluster deserves investigation even when individual scores never crossed 0.54. Shared desks and family devices can cause false alarms. Verify ownership and context before escalating.
4. In **Performance**, explain the recorded internal results. Phase 5C recovered 53 of 72 burst groups, with zero burst applications over the fixed cutoff. This is a limitation of early detection.

## Analyst controls

- The queue ranks groups by maximum member score, then size. RT numbers are session display aliases. Application detail lists the original ring ID. Search names, IDs and exact entity text, filter the queue, mark a group reviewed or reopen it. Review flags exist in the current tab only and reset on reload or dataset change.
- Select nodes to inspect people or shared identifiers. Solid links are exact shared tokens. Dashed links denote inferred membership. The central entity list is scoped to the displayed graph. Identifier links in the detail panel search the whole file. The graph supports keyboard selection, zoom, expansion and Escape. Large networks may need zoom or scrolling.
- **At decision** limits the graph and timeline to the selected row and its recorded earlier links. It does not replay a whole historical portfolio. The queue, ring metadata and full-file identifier searches remain retrospective.
- **Applications** includes ungrouped alerts. Search, filter and sort, then open the application detail. Export scores always contains all loaded rows with the official three-column header.
- **Upload CSV** accepts synthetic, UTF-8 PS-02 input only, 1–5,000 rows, up to 8 MiB. The engine validates the eleven columns. Labels are never required. Only the local server receives the file. The app uses a temporary directory, removes working files on completion and keeps the displayed result in browser memory. Built-in cases are cached by the running local process. Restart after changing engine or built-in files.
- **Performance** reads the recorded Phase 5 comparison table. It never evaluates uploaded rows against hidden truth. Scores rank risk and are not probabilities. Review flags do not approve or reject loans.

## Integration

Both the checker and console run run.py. The console requests an extra evidence file for explanations. The only bundled demonstration is the synthetic submission dataset. Use Upload CSV to inspect other synthetic applications. Keep this local demo on loopback.
