# Demo to do app

A small web app with one bug left in on purpose. EzShot will use it to check that it can catch a real failure.

It is plain HTML, CSS, and JavaScript. Tasks are saved in the browser with `localStorage`. There is nothing to install or build.

## Run it

From the root of the repository:

```powershell
python -m http.server 8080 --directory examples/demo-app
```

Then open <http://localhost:8080>. Press `Ctrl+C` in the terminal to stop it.

## What should work

- Add a task by typing it and pressing Enter or **Add**. Blank tasks are ignored.
- Complete a task with its checkbox. Click again to undo it.
- Delete a task with its **Delete** button.
- New and completed tasks are still there after a refresh.

## What is broken

A deleted task comes back after a refresh.

1. Add a task called `Buy milk`.
2. Delete it. It leaves the list.
3. Refresh the page.

**Expected:** `Buy milk` stays deleted.

**Actual:** `Buy milk` is back in the list.

The Delete button in `app.js` removes the task from the page but not from `localStorage`. Please leave it that way, since the bug is the point of this app.

## Start over

Since deleted tasks come back, clear the saved ones from the browser console:

```js
localStorage.clear()
```

Then refresh the page.
