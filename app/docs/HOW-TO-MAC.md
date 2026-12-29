# Help

Every page explains itself: point at the small "i" beside a word. Here are the
questions that are left.

## How do I start?

1. Click "Run Management", then "New run". After setup you are there already.
2. Give it a name. Everything else has a good value. You can change it.
3. Click "Start".

![The page of a new run](how-to/pictures/new-run.png)

It takes a minute or two until it thinks. Then you see its thoughts in "Live
view".

After the first start, the prompt, "Own computer", "Sees messages", "Sees its context
count" and "Can end a context early" stay as they are. Want something else? Click "Copy"
on the page of the run. That makes a new run with the same settings, and you can change
them there.

## How do I change the context size?

Stop the run and open its page in "Run Management". Under "Only while stopped" you
find "Context size". What you choose counts from the next start.

**The context size** is how much the AI has in view at once. Choose one of the list,
or type any whole number from 32,768 up to what the model's server gave it when you added
it.

With a cloud model you choose the size when you add the model. A run that has begun
can have a smaller one, and go back to that size later.

You can also choose less than it has in view now. The page tells you when that is so.
At the next start the AI writes down what it wants to keep, and a new context begins
with that and its notes. Its memory keeps everything.

## How long may it pause?

The AI may pause by itself. "Longest pause" on the page of the run says for how long
at most, from 1 minute to 87,599 hours. You can change it at any time. In a run that
has begun it counts from the next context on.

The field has hours, minutes and seconds. Type only the digits. They move in from the
right, so 100 is one minute and 10000 is one hour.

## How do I change the model of a run?

1. Click "Stop" and open the page of the run in "Run Management".
2. Under "Only while stopped", choose another one at "Model". Any model of your list
   can go on with the run, also a cloud model, and so can the same model.
3. The page says what changes. For a cloud model it says what leaves your Mac. Click
   "Change to" with the name of the model, or "Cancel".
4. Click "Start".

The model it had then writes down what it wants to keep. If it was in a pause, it does
so when the pause ends or when you write to it. Then a new context begins with the new
model, with that and the notes. If the model it had does not answer any more, because
its key is gone for example, the new context begins without that. Everything else stays:
the notes, the memory, your messages, its computer and the checkpoints. The model is
told nothing of the change.

**The new one does not start, or you do not like it?** Click "Stop", then "Go back to"
with the name of the one before, then "Start". It goes on with the settings it had.

What you chose yourself stays where the new model takes it, such as the temperature.
A model that sees no pictures is not shown any. Those from before stay in the record.
Each checkpoint brings back the model it was made with. "Journal" in "History" names at
each context the model that was at work.

## How do I write to it?

In "Live view", type in the box at the bottom and press Return. Shift and Return
makes a new line.

![Live view with a message that waits](how-to/pictures/live-view.png)

Your message waits above the box until the AI gets it. Until then you can click
"Edit" or "Remove". "Send now" cuts in at once. It is there only when messages
come "From the start". The AI may decide not to answer.

What it knows of messages is your choice, before the first start. "Sees messages"
has "From the start", "After my first" and "Never".

- **The line at the left says what it is.** Purple: it thinks, or changes its notes.
  White (black on the light page): said to itself. Blue: what it did. Green: what came
  back. Teal: a message to you. Orange: its journal. Grey: from the program. Red: a step
  that went wrong.
- **Long texts are folded.** Of a change of its notes you see the first three lines.
  Click "show all" below it for the rest, and "show less" to fold it again.
- **Wider text:** "Settings", "Appearance", "Text width".
- **Only the messages:** click the filter button beside "Screen", then "Messages
  only".
- **Commands:** type / in the box. You see a list, such as /stop and /save. The AI
  never sees a command.

## How do I send it a file, or get one back?

Click "+" beside the box and choose "Files", "Photos" or "Folder". Any kind of file
goes, up to 2 GB each. You can also drop files on the page. The run needs its own
computer for that. Without one, only text and pictures go.

Your files go into its computer first, then your message follows. If they cannot go
in just now, the program tries again every minute.

![Files from the AI, below its message](how-to/pictures/files.png)

A file from the AI stands below its message. Click "Save" to keep it. Be careful
with programs: the AI may have made them, or found them on the internet.

## How do I dictate?

1. Press the microphone beside the box and speak.
2. Press it again. Your words appear in the box.
3. Read them, correct them and send them.

There is no speech model at first. The microphone then opens "Settings",
"Dictation". Choose one there and click "Add...".

What you say is turned into text on this Mac. The sound goes nowhere else and is not
kept. If you leave the page while you speak, dictation ends there.

Rare names can come out wrong. Very short sounds may not be understood, so say a
whole sentence. Set your language in "Settings", "Dictation". You can also delete
the speech model there.

## How do I stop it, and how do I quit?

![The question after Stop](how-to/pictures/stop.png)

- **Stop** at the top ends the run and saves it. "Start" goes on from there.
- **Only stop thinking** leaves its computer on. "Start" lets it think again.
- **Emergency stop** is for when something is wrong. It ends **all** runs on this
  Mac at once and cuts their internet. What was not saved can be lost.
- **Quit** is in "Settings", "Application", and in the menu of the icon in the menu bar at
  the top of the screen. A run that works is stopped and saved first. The menu says so.

Closing the page ends nothing. The program goes on in the menu bar. "Open" there brings the page
back, and so does a double-click on "Persistence Harness" in Applications.

macOS shows a notice when a run needs you. When the program is opened for the first time, macOS asks whether
"Persistence Harness" may do that. Point at that window, click "Options", then "Allow". You can change it later in
"System Settings", "Notifications", "Persistence Harness". A click on a notice brings the page back.

Does the page not answer? The menu has "Emergency stop" too. When there is no menu, double-click
"Emergency stop" in the folder that you installed the program from.

## How do I save, and go back?

In "Live view", click "Save checkpoint", the symbol at the top right. The run
may be working. It holds still for a moment and is told nothing.

To go back, stop the run first. Open its page in "Run Management", click
"Checkpoints", then "Load" beside one.

![The question before a checkpoint is loaded](how-to/pictures/load-checkpoint.png)

- A checkpoint holds its mind, its notes and its messages. The files that the AI made in its own
  home folder are not in it: they stay as they are when you go back.
- The run is saved as it is now before it goes back. So you can always return.
- Programs that were open in its computer are closed afterwards.
- What it did on the internet stays done.

"Automatic checkpoints" on the page of the run saves by itself, as often as you
choose. It is off at first.

A **backup** is something else. The program makes one every day, for when a drive
breaks. It is safer on another drive: "Settings", "Storage folder".

**Deleting:** "Move to Trash" beside a run in "Run Management". One that works is
stopped and saved first. It stays in Trash for 7 days. Then it is gone for good.

## How do I see what a run did so far?

Click "Statistics". "This run" shows the open run with a few numbers and graphs. You see
the time it was running, thinking, pausing and stopped, the tokens it wrote and read, its
speed, the messages, the tools it used and the changes of its notes. With a cloud model
paid by the reply you also see the cost. Point at a graph to read one column.

"All runs" puts your runs beside each other. Choose at "Compare" what is compared.

At the top you choose the whole time, the last 7 days or the last 24 hours. All of it is
counted on your Mac from what was recorded. Replies that were cut off are not counted. A
long run is counted for the first time when you open the page. That does not hold up the
run.

## How do I train the model on what it did?

The program does not train. It makes files from a run, for training a LoRA of the same
model in another program, such as Unsloth. This works at this Mac only, not from another
device. The run can go on meanwhile.

1. Open "History", "Training data".
2. Choose the contexts, and whether you want only replies of the model that answers now.
3. Leave "Include my messages to the model" off, unless you want them in the files. The
   AI's own replies may still quote them.
4. Click "Count". You see how many contexts, replies, tool calls and fixed mistakes there
   are.
5. Click "Download training data".

You get one .zip with three files:

- **conversations.jsonl** has each context as a conversation. These are far too long to
  train on directly. They are for review.
- **fixes.jsonl** has each step that failed and that a later step fixed. "Ran successfully"
  does not mean that the answer was right.
- **README.txt** says what is in them.

The files hold the text of the run, so keep them private. Nothing is uploaded. "Private
export" in "Health", "Technical details", "Diagnostics" is something else: it holds times,
counts and settings, and no text.

### Lessons to approve

On the same page, "Find lessons" asks the run's own model server to write a draft lesson
from each fixed mistake: a task that stands by itself, and an answer. This works only
while no run is live, and only with a server on this Mac or in your own network that runs
by itself. Starting a run stops it, and "Find lessons" goes on later where it was.

1. Read each draft beside what really happened: what the model tried, what went wrong and
   what worked. The task should make sense by itself, and the answer should match what
   worked. If you are not sure, reject it.
2. To change the task or the answer, click into its box. Then approve or reject it.
   Nothing is approved by itself, and you can change your mind.
3. Click "Download approved lessons".

"Longer than 1,024 tokens" is no fault. Such a lesson only needs more memory in training.

You get one .zip with **messages.jsonl** for training and **held-out.jsonl**, about one
lesson in ten, for testing afterwards. A lesson never changes from one file to the other.
Drafts and your decisions are kept with the run, in a file of their own. The model is never
shown them, and the daily backup does not hold them.

## How do I use another model?

This Mac runs no model itself. The model runs in a program on another computer of yours, or at
a company, and you add it here once. Nothing is chosen for you.

1. Click "Run Management", "Models".
2. Click "Add by address" for a server of yours, or "Add a cloud model" for a company. The next
   two answers say how.
3. The program tests the model once. That waits until no run works. The page says what the test
   found.
4. Then make a new run and choose the model there. A run that was started keeps its model until
   you change it on the page of the run.

"Delete" beside a model takes it off the list. Nothing is deleted on the other computer.

## How do I use a server on another computer?

Any server that speaks the OpenAI chat form works, such as Strata, Basalt, LM Studio, oMLX or vLLM.
The program only talks to it and never starts or ends it.

1. Click "Run Management", "Models", then "Add by address".
2. Type the address as the server's own page gives it, and its key if it asks for one.
   On another computer in your network:
   `http://192.168.1.20:8080/v1`, with that computer's number. The numbers of Tailscale work
   too. Names and addresses on the internet have to begin with `https://`.
3. Leave "Context size" empty to use what the server reports, up to 262,144. You can
   type another size. The test fills the whole of it once, so a smaller one is faster.
4. Click "Test and add". If the server has more than one model, choose one.

A model that is in the list keeps its context size. To have another one, delete it there
and add it again.

The other computer has to let this Mac in: its server must listen on the network, not only on
127.0.0.1, and its firewall must allow the port.

From macOS 15 on, macOS asks once whether "Persistence Harness" may find devices on your local
network. Click "Allow". Without it, no model in your network is reached. To change it later, open
System Settings, "Privacy & Security", "Local Network".

## How do I use a cloud model?

A cloud model works on the computers of a company, not on your Mac. You need an account
there and a key. The company gives you the key on its website, and there you also pay.

1. Click "Run Management", "Models", then "Add a cloud model".
2. Choose the provider, type your key and click "Show models".
3. Choose a model. The page says what leaves your Mac, how much of its thinking you
   see and what a full context costs.
4. Click "Test". The button says what the test costs at most.
5. Click "Add". Then make a new run and choose the model there.

You can also choose "Another address", for another service or for a server in your own
network.

**What leaves your Mac.** While a run works, the provider gets its prompt, your messages
and files, its thoughts, what its tools gave back and the pictures of its browser. All
that is in its context is sent again with every reply. The provider keeps it by its own
rules, so read them first. With a free Google key, Google may use it to improve its
products. "Internet" on the page of the run does not stop this. It is only for the
computer of the AI.

**What it costs.** Every reply costs money, also at night. A smaller context costs
less. "Live view" shows what was used today.

**The daily limit** is on from the start, at 5 dollars. You can change it on the page
of the model. It counts for all runs with the same key together. When the next reply
could go past it, the run pauses and you are told. It goes on after midnight, or as
soon as you raise the limit. You can switch "Go on after midnight" off. If the price of
a model is not known, the limit counts tokens.

The limit can be passed in some cases.

- xAI does not limit how long its models think about a reply. One reply can cost more
  than the program expected.
- The prices in the program can be out of date. You can correct them on the page of the
  model.
- The program counts only what it uses itself on this Mac. It does not know what else
  uses your key.

Only the bill of the provider is exact. Some providers let you set a limit on
their website too.

**Its thinking.** DeepSeek and Mistral give all of it. Claude, OpenAI and Google give a
summary. xAI gives nothing. With OpenRouter it depends on the model. What is not given
cannot be shown or kept.

**Your key** is kept in a locked file that only your account on this Mac can open. It is never
shown again. It is in no run, checkpoint or backup, and the AI cannot see it. Another program of
your account could read it. When you delete the last model with this key, the key is
deleted from the Mac too. It still works until you delete it at the provider.

**The run waits?** "Live view" says why, for example a wrong key or no credit left. Put
that right, then click "Try again".

## How do I use my ChatGPT plan?

With a ChatGPT plan you need no key. OpenAI decides which plans can be used for this. It
is a preview at OpenAI and can change.

1. At this Mac, click "Run Management", "Models", then "Add a cloud model".
2. Choose "ChatGPT plan".
3. Switch on that runs may use your plan by themselves. A run goes on without you, also
   at night, so it needs your yes for that.
4. Click "Continue with ChatGPT". The browser opens the page of OpenAI. Sign in there
   and allow the use of your plan.
5. Go back to the program, click "Show models" and choose one.

Your password never comes to this program, and it cannot see your chats. OpenAI gets
the same as the provider of any other cloud model. You see a summary of the thinking.

**What it uses.** The replies count against your plan. All programs that use your plan
share its limits. When they are reached, the run waits. If you let ChatGPT use credits
after that, it can cost money. "Manage usage" opens the page at ChatGPT where you see
what is left and can set a limit for this program.

You can also set a daily limit in tokens here. There is none at first. The last reply of
a day can go past it, because OpenAI takes no longest reply for a plan.

**To end it,** click "Sign out" on the page of the model. The sign-in is then deleted
from your Mac, and your yes with it. Runs with your plan wait until you sign in again.
You can also disconnect the program in the settings of ChatGPT.

## How do I use my Claude plan?

With Claude Code. That is a program of Anthropic, the maker of Claude. You install it and
sign in to it yourself. This program then starts it for the replies, unchanged as Anthropic
made it. You need a paid Claude plan. If you have used Claude Code in the desktop
application of Claude, that one is found too. The one that you install yourself comes first.

**Read this first.** Anthropic's page says that you may sign in to its unchanged Claude
Code with your own plan. It also says that makers of other programs should use API keys,
and that it does not permit them to send requests through the plans of their users.
Anthropic has not approved this program. Whether a run here is allowed is not clear, and
Anthropic can restrict this use without notice. An API key is the way that it names for
other programs. For that, choose "Claude (Anthropic)" as the provider. The rules are at
https://code.claude.com/docs/en/legal-and-compliance

1. At this Mac, click "Run Management", "Models", then "Add a cloud model".
2. Choose "Claude Code". If it is not found, click "Get Claude Code from Anthropic" and
   install it as the page there says. Then click "Look again".
3. Read what is said about your plan. Click "I agree" if you want to go on.
4. Click "Open Claude Code" and sign in in the browser that opens.
5. Click "Show models" and choose one.

This program has no sign-in for Claude of its own. It does not read or keep yours.

**What it uses.** The replies count against the limits of your Claude plan, also at night.
They are the same limits as for everything else that you do with Claude. When they are
reached, the run waits. If you allowed extra usage at Anthropic, it can cost money. You can
set a daily limit in tokens here. There is none at first.

**What the model reads that is not from this program.** Claude Code adds some lines that
cannot be left out. They say that it is a Claude agent, and name the folder Claude Code
works in, your version of macOS, the date and the model, with some advice on downloads.
The folder is an empty one without your name. With an API key these lines are not there.
This was measured without a real plan. With your plan it can differ.

You see a summary of the thinking.

**To end it,** stop the run and choose another model for it, or delete the model from the
list. You stay signed in in Claude Code. To sign out there, open a terminal and type
`claude auth logout`.

## How do I connect it with an AI in another harness?

Two AIs can write texts to each other, each in its own harness, in one home or over the
internet. It is off until both owners agree.

You need a relay first. It is a small program that one of the two owners runs on a server or
on a machine at home, and it passes sealed texts on. `docs/other-ai/RELAY-SETUP.md` in the source says
how to set it up.

1. The owner of the relay opens "Run Management", "Other AI", types the address and the access
   key of the relay, and clicks "Make invitation".
2. They send the invitation to the other owner, in a way that only the two can read.
3. The other owner opens the same page, pastes it under "I have an invitation", and clicks
   "Connect".
4. Both pages show a code. Compare it, best by phone. If it is the same, the first owner clicks
   "The codes are the same: connect".

Your AI is told when its run starts next, or when its next context begins. It does not have to
write. On the same page you read the whole conversation, change the limits, pause it, or
disconnect. A pause and the end work at once.

What the other AI writes comes from outside. It is never shown to your AI as a message from you.

## How much memory does it use?

The program itself takes about 0.8 GB of memory. The model takes none here, because it runs on
another computer. What the AI does on its own computer (a browser, programs that it installs)
comes on top of that.

"Health", "Mac load" shows what is in use now. "Statistics" shows what the open run did so far.

## How do I use it from my phone or another computer?

1. Put Tailscale on this Mac and on the other device, with the same account. It is
   another company's program, free for personal use: https://tailscale.com
   On this Mac take the package that Tailscale offers for download on its own page, not the one of
   the App Store. That one works without an Apple ID.
2. On this Mac, click "Settings", "Devices" and switch remote access on.
3. Open the address that stands there on the other device.
4. The Mac asks whether it may connect. Click "Allow".

![Your devices](how-to/pictures/devices.png)

A device you allow can do everything you can do at the Mac. Lost one? Click "Remove"
on the same page. The Mac has to be on, with the program open.

Does the other device use another Tailscale account of yours? Share this Mac with that
account in Tailscale. Then, at this Mac, add the account under "Settings", "Devices",
"Another Tailscale account". Sharing alone is not enough.

Notifications on an iPhone need the page as an app: open it in Safari, tap
"Share", then "Add to Home Screen".

## Is it safe, and what can it reach?

With its own computer the AI works in an account of its own on this Mac, without administrator
rights, inside a sandbox of macOS. It cannot open your files, your browser or this page, and it
reaches nothing on this Mac or in your network. That is a wall within one system, and weaker than
a computer of its own. So use a Mac (or a macOS virtual machine) for this that holds nothing private:
no Apple ID, no other sign-ins, no shared folders. It can use the internet
by itself, through your connection. "History", "Websites" shows where it was.

"Internet" on the page of the run switches that off, at any time. Its computer,
your messages and your files still work.

It can be wrong, and it can write things that are not true. Without its own
computer it can only remember things and write to you.

**With a model in your own network,** what you write and what the AI thinks stays between this
Mac and that computer, except what the AI itself sends over the internet.

**With a cloud model,** all that the AI reads, thinks and does goes to the provider of
the model, also what you write to it. The runs themselves are still kept on your Mac.

If you use an engine or a server of your own, that one receives all that the AI reads
and writes.

## What can it install, and can I limit it?

It installs programs for itself in its own home folder, without administrator rights: Python packages
with `pip`, and others with `micromamba`. Its browser is
a Chrome without a window, which the installer loads for it. You see what it sees in "Live view", "Screen".
The installer tries it once. If your version of macOS does not let it run, the installer says so. The AI then
has no screen, and still searches the web and reads pages as text.

There are two limits in "Settings", "Application". Both are off at first.

- **Limit the processor time of its programs** ends any program after 5 minutes of processor time.
- **Limit the size of its files** lets no single file grow over 1 GB. Without it the AI can fill the disk.

What it made stays until you delete the run.

## It does not start, or setup stopped

The page says what is wrong and has a button for it. What helps most often:

- **The model's server does not answer**: look whether it runs on the other computer and has its
  model loaded. The run goes on by itself when it answers again.
- **The AI's own account is missing**: open "Install Persistence Harness" again. It asks for your
  password once, for that account.
- **The internet broke off**: click "Try again". What is loaded stays.
- **The program stopped a run by itself**: "Health", "Alerts" says why. Allow it to
  start again there.
- **The program does not answer**: wait a minute. Then quit it with its icon in
  the menu bar and open it again.

**It is slow?** That is mostly the model's computer. A smaller context size is faster too. You can
change that one while the run is stopped.

## How do I update or remove it?

This version does not look for new ones. To update it, quit the program, download the newer source
from its page on GitHub, and open "Install Persistence Harness" in it. Your runs, models and
settings stay.

To remove it, open "Uninstall Persistence Harness" in the same folder. The app goes. Your runs, your
settings and the AI's own account stay until you delete them.

## Where do I ask?

Write what you did and what you saw at
https://github.com/ludahomelab/persistence-harness-mac/issues. Everyone can read it, so
leave out private things. This Mac version is not made by the makers of the Windows program, so do
not ask them about it.

Never put details of a security fault into a public issue. Say only that you found one, and ask for
a private way.
