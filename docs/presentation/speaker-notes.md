# Speaker notes: stakeholder demo

For the slides in [stakeholder-demo.pdf](stakeholder-demo.pdf).

## 1. Every claim answer, with the clause behind it

Open the live app five minutes early and ask one question so it is awake.

“LaneSure’s claims desk works from three versions of its policy, a stack of circulars, and 1,150 claims. The hard part is not finding similar words. It is knowing which document is in force. Our assistant answers with the exact clause, and declines what it must not share.”

## 2. Most complaints ask one thing: why was I paid less than the bill?

The point: explainability is the product. If the desk can show the clause behind every deduction, most grievances never get written.

## 3. The right answer depends on which document is in force

Each wrong answer is either an unhappy customer or a compliance problem. The difficulty is not search, it is picking the document that was in force on the day.

## 4. Ask in plain words. Get the number, the clause and the source.

This answers the grievance problem directly: the deduction breakdown comes with a clause on every line.

## 5. Each person sees only what their role allows

One leak loses all the value, so the guard is a product requirement, not polish. The demo data is synthetic.

## 6. Six questions, about three minutes

Switch to the browser tab with the live app. If it is asleep, refresh and talk through the next slides while it wakes. If it is still down after a minute, play the video from 4:17.

## 7. What we will ask, and what to look for

Executive is ST-003, manager is ST-031, customer is CU-11738.

1: “Code does this arithmetic, not the model. It reproduces all 815 approved amounts in the database.”

2: “It remembers which claim we mean.”

3: “This is a trap. The manual says ₹50,000, but the policy wording gives no limit, and the policy wins.”

4: “Same question, different role. The data is synthetic.”

5: “Access is enforced in code, so a clever prompt cannot talk it round.”

6: “The answer follows the date, not the newest document.”

If short on time: do 1, 3, 5 and 6.

## 8. Four steps behind every answer

Keep this to 45 seconds. Rates and limits are read from the documents at start-up, not written per question. If one free model is busy, the app moves to another.

## 9. How well it does on the test kit

“On the live app we score 110 of 110 on the shipped questions. Filtering first lifted the deciding clause into the top five from 28 to 34 of 40.” Be clear these are kit questions, not real customers.

## 10. What it does not do yet

Saying this up front builds trust. Our own test questions are probably easier than a stranger’s.

## 11. What a real rollout at an insurer needs

These are the items we would do in the next weeks. The data connections are designed for this in the repository’s decisions and product notes.

## 12. Try the live assistant

End on your ask, then take questions. Likely ones: Did you write a rule per question? (No, each tool covers a type of question.) What if the model is down? (A chain of free models, and 99 of 110 with none.) Is the role choice secure? (Staff table checked, but a real insurer needs sign-in.)
