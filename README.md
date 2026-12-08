# Move-In Packing Priority (Merge Sort)
## Problem
When you move, you want the boxes you need first to come out of the truck first. This app gives each box a score and sorts the boxes with Merge Sort. It shows the unpack order and the truck loading order.

Each box has a label, a weight (0.1 to 50 kg), a fragility (1 to 5) and a priority (1 to 5).

**Score = priority x 10 + fragility x 3 + weight x 0.5**

A higher score means unpack sooner. Priority counts the most because it tells how soon you need the box. Fragile boxes come out early so they do not get crushed. Heavy boxes get a small bonus because they are hard to move later.
## Algorithm
I chose Merge Sort. It is stable, so boxes with the same score keep their original order. It is also easy to show: split the list in half, sort each half, then merge.

The list does not need to be sorted first. The app checks every row before sorting and needs 1 to 20 valid boxes. If a row is wrong, it shows the row number and the reason.

During the simulation, yellow boxes are being compared, dark green is the box that moves next, light green boxes are already merged, blue boxes are in the part being worked on, and grey boxes are waiting. Each step also has one sentence that explains it.
## Demo
Splitting the list:

![Split](screenshots/step2_split.png)

Merging two halves:

![Merge](screenshots/step6_merge.png)

Final result:

![Done](screenshots/step40_done.png)
## Computational Thinking
![Flowchart](screenshots/flowchart.png)

**Decomposition:** Check input, compute scores, split the list until each part has one box, merge the parts back in order, save each step, show the result.

**Pattern Recognition:** The list is split the same way again and again. Each merge compares the first box of each half and moves the higher score. When one half is empty, the rest of the other half moves over.

**Abstraction:** The user sees box names, scores, the boxes being compared and the merged list. The user does not see the recursion, index variables or internal IDs.

**Algorithm Design:** Input is a Gradio table. Each box is a dictionary in a list. The app checks the input, computes scores, runs Merge Sort and saves each step. Output is a step by step picture and the final order.
## Steps to Run
```
pip install -r requirements.txt
python app.py
```
Then open http://localhost:7860. To run the tests:
```
pip install pytest
python -m pytest -v
```
## Render Link
https://cisc121-packing-priority.onrender.com

The free plan sleeps when not in use, so the first visit may take about a minute.
## Testing
All tests are in `test_app.py`. Python `sorted()` is only used in the tests to check the answer. All tests pass.

Normal cases: 6 mixed boxes, an already sorted list and a reversed list all came out sorted from high to low score as expected. 200 random lists gave the same result as `sorted()`.

Edge cases: one box stayed the same. Four boxes with the same score kept their original order.

Bad input: an empty table, weight "heavy", fragility 8, priority 2.5, a missing label and 21 boxes each showed a clear error message as expected.

Error message for fragility 8:

![Error](screenshots/error.png)
## Author and AI Use
Erxuan Wang, CISC 121, Fall 2026

Sources: Gradio docs, Render docs, CISC 121 course notes.

AI use (Level 4): The code I wrote myself.I used ChatGPT to help me identify errors in the code and assist me in making the necessary corrections, as well as to fix grammatical and descriptive errors in the comments.Finally, I personally reviewed the changes that ChatGPT made to the code.
