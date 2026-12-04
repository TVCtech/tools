# TVC Tools

The existing calculators remain public. `index.html` links to each calculator
and has a **Login** link at the top left.

## CALSIS wheel and spacer assembly

`Calsis160WheelSpacerCalc.html` includes a live SVG side view using the owner's
wheel/bracket, thread and 90 mm T-spacer captures. Four clickable kit pictures
appear when the **rounded fitted stack** reaches 90 mm:

- **Original kit:** 40, 20, 10, 5, 3 and 1 mm spacers.
- **Plain 90 mm:** adds through-hole 90 mm spacers, including multiples where
  needed. Wheel bolts pass through the complete stack.
- **90 mm T:** uses as many 90 mm T spacers as fit, with the remaining height
  made from smaller spacers above the uppermost T. Wheel bolts engage in that
  uppermost T's tapped section; separate mounting bolts are omitted.
- **Custom T:** enter one custom T-spacer height in whole millimetres. Exactly
  one custom T is used, with smaller spacers above it. The tapped top is fixed
  at 25 mm and the untapped bottom at 15 mm; the middle varies. Custom T spacers
  must be at least 90 mm tall. Custom height must fit inside the required stack.

The original kit is the initial choice. A selected kit is retained within the
page; below 90 mm all calculations use the smaller spacers, and the retained
choice returns when the stack reaches 90 mm again. The kit selector is hidden below
90 mm; this applies to custom T spacers as well. The table, bolt result and drawing update together. Rounding to the
nearest whole millimetre is preserved. Invalid custom entries clear the prior
result and show an inline message; no popup is used.

Bolt engagement uses the actual fitted stack and the existing 7.5 mm
bracket/washer allowance, with 5 mm minimum and owner-selected 22 mm maximum.
Bolt sizes use 5 mm increments below 70 mm, then 10 mm increments from 70 mm upward. For T spacers only the blocks **above the
uppermost T** are added to the clearance length. A 100 mm stack therefore uses an M8 × 120
bolt with the original/plain kit, or M8 × 35 with a 90 mm T plus 10 mm spacer;
These give 12.5 mm and 17.5 mm engagement respectively. A 200 mm stack using two standard 90 mm T
spacers plus 20 mm uses M8 × 45, again with 17.5 mm engagement. These limits
are calculation inputs, not an
independent verification of the hardware's thread strength or clearance.

The top wheels carry a 20 mm spring directly under the wheel bracket, with the
spacers below it, so they take 20 mm less in spacers than the fixed wheels. The
bolt passes through the spring as well as the spacers, so the spring counts in the
bolt clearance like the spacers it replaces and the top wheel bolt matches the fixed
wheels. A set of 6 wheels has 2 sprung top wheels and a set of 9 has 3. The
**Top Wheels (Sprung)** result gives the shorter spacer stack and its bolt, with the
note that this is a starting point and adjustments may be needed. The chosen kit is used for
the top wheels where it applies to the shorter stack; otherwise the original kit is
used. The stack table has a column for each wheel type, and its 6 and 9 wheel columns
count 4 fixed + 2 sprung and 6 fixed + 3 sprung wheels. When the fixed stack is
shorter than the spring there are not enough spacers to remove, so the page says
**Sprung wheel may not fit**, keeps the fixed-wheel result, and the totals count the
fixed wheels only. The assembly panel draws a fixed wheel and a sprung top wheel. The
spring is drawn from the STEP file's dimensions: 1.6 mm wire on a 10 mm coil (11.6 mm
outside), 2.3 mm pitch, 20 mm long.

Every wheel set takes two M8 bolts per wheel. **Bolts needed**, at the bottom of the
spacer breakdown, lists the bolts for 6 wheels (system on its own) and 9 wheels (with
the battery pack). Fixed and sprung wheels are combined when they take the same
length and listed separately when they do not.

The numbers that differ between CALSIS systems are kept in one JSON data block,
`<script id="calsis-systems" type="application/json">`, rather than in the code.
The block holds the offset, bolt thread, bolts per wheel, wheel stack, thread
limits, spacer sizes, spring length, wheel sets and button picture. This public
page carries the CALSIS 160 only. Logged-in accounts receive private copies with
the same code and only their own systems in the block; that data is kept in the
private repository. With one system the page shows no system choice. With two or
more, a **System** button under **Back to Tools** opens picture cards in the order
given, and the page opens on the first. Resting the mouse on a card shows a larger
picture. `?system=<id>` opens a given system. A system with any measurement still
`null` is shown greyed out as waiting for measurements and cannot be chosen.

Supplied drawing dimensions: bracket width 63 mm, assembly height 31.9 mm,
wheel diameter 29.8 mm, rectangular spacer width 63.5 mm. Individual spacer
heights and thread engagement share one physical scale. The T-spacer drawing
marks engagement inside the uppermost T section; through-hole kits show thread
below the stack. Blue engagement annotations are on the left, with spacer
labels on the right. Custom T profiles are schematic SVGs with the fixed
25 mm top and 15 mm bottom, rather than stretched copies of the 90 mm capture. The bolt image is
registered under the left socket head; its 8 mm-wide/20 mm-long thread texture
is repeated and clipped, so changing bolt length does not stretch the pitch.
For more than 80 blocks, the drawing shows a combined stack and retains the
quantities instead of creating an unbounded number of SVG elements.

`assets/calsis-wheel/` contains cropped/downsampled browser copies and dimension
references. `reference-images.zip` preserves the original upload, including
the dimensioned 90 mm spacer. No generation or redrawing was applied to the
wheel/thread/T-spacer captures. Keep the assets folder alongside the HTML when
using it offline.

Focused browser checks (Playwright and Chromium, as below):

```sh
python3 -m unittest discover -s tests -p test_wheel_spacer_browser.py -v
```

They check actual-stack rounding, image loading, per-block dimensions, bolt
origin/length and engagement, standard kits (90/100/144/180/200 mm examples),
stacked standard T spacers, the single-custom-T rule, fixed custom top/bottom
geometry, short T screws within the tapped section, selector thresholds and
keyboard selection, custom validation and recovery, left-hand label placement,
mobile and print layout, retention of the original upload, the sprung top wheels,
the bolts-needed list, the 160-only public data block, and the system button
(using made-up test systems, so no private system data is needed).

## Stock Cut plan

`stock_cut_plan.html` is a public, self-contained HTML/CSS/JavaScript calculator.
It runs offline too, without libraries or uploads. It plans up to 2,000 pieces
from one stock length with start/end trims and saw kerf. All calculations use
integer thousandths of a millimetre; finer inputs are rejected, not rounded.

Bare cut-list pairs mean **length × quantity**: `400 x 2` is two 400 mm pieces.
Quantity-first entries need an explicit unit: `2 x 400mm`. This fixes the
original Python parser's ambiguous interpretation of `400 x 2`. Units mm, cm
and m can be mixed in the list; the separate settings fields are in mm.

The accepted default reserves a full kerf after each piece, except when the
last piece finishes exactly at the usable stock end. Trims are total removed
lengths, including trim-cut kerf. An explicit between-pieces-only option is
also available. Offcuts, kerf loss and trim loss are reported separately;
diagrams account for every part of each purchased length.

The planner compares first-fit and best-fit decreasing. For at most 24 pieces
it also tries a bounded search (20,000 nodes). It claims a minimum stock count
only when the plan reaches a valid lower bound or the search completes. Other
results explicitly remain heuristic; minimum stock count does not mean the
best possible distribution of reusable offcuts. Identical cutting patterns
are grouped. Edited/cleared inputs invalidate both the displayed plan and its
exports. Reports can be copied, downloaded as text, or printed with diagrams.

Focused checks:

```sh
node tests/stock-cut-plan.test.cjs
python3 -m unittest discover -s tests -p test_stock_cut_browser.py -v
```

The browser check requires Playwright and Chromium, as described below. It
also checks the standalone file, mobile layout, scaled segments and report
exports. Algorithm checks include an independent exhaustive small-case oracle.

## User access

`users.html` opens a login form with an **Account** text field and a
**Show/Hide password** button. The old `staff.html` bookmark redirects here.
The shared Users page starts with an empty account field. Enter the account
name supplied by the owner. Company logins receive technician
tools; Admin also receives admin tools. Each account has its own encrypted
page, password and browser login record. A customer directory is not displayed.
Company logins are shared credentials, rather than individual employee accounts.
The **Your tools** link in the top header returns from every framed tool to
that account's assigned tools. The duplicate viewer return bar is omitted so
tools fill the space below the header. SS7 sees **SubSea7 Home Page** without
an access-role subtitle. There is no public-tools menu link in the
user-area navigation.
Named accounts with an assigned calculator open a private wheel tool in their
account frame. Other accounts retain the public CALSIS 160 calculator link.

The private wheel package lives in `TVCtech/tools-private/tools/calsis-wheel/`.
Supply it on the first build with
`python3 scripts/rebuild_staff.py --wheel-source /private/repo/tools/calsis-wheel`.
The private key file retains that source path for later builds and password
changes. The account policy controls the exact systems and order in each copy;
unlisted accounts receive no private wheel tool. Missing or invalid private data
stops the build before output changes. Never substitute the complete catalogue
as a fallback.

Each assigned copy embeds its selected system data and pictures, including SVG
drawing assets. No private pictures or catalogue files are copied into public
assets. Its internal Back button is hidden; the account header supplies Your
tools and Logout. The common calculator skips address-bar updates inside its
opaque frame, while standalone public links retain system query parameters.

Optional encrypted account checks:
`TVC_WHEEL_SOURCE=/private/repo/tools/calsis-wheel python3 -m unittest discover -s tests -p test_wheel_accounts_browser.py -v`.
It opens in the same tab with an account-name return parameter, so Back to Your
Tools restores that account even with session-only access. Public calculator
visits retain their normal public-tools return link. No credentials enter the URL.
Account page names and older repository revisions can still reveal identifiers;
the login form does not promise to conceal their existence.

Account metadata for rebuilds is retained in the private build-key file.
`staff-account-settings.json` is only a generic marker that a private account
index is required. The previous public account index is removed on rebuild.

**Remember this browser** stores an unlocking value in that browser profile,
with no expiry. Unchecked, access is retained in tab-session storage instead.
**Logout** clears all accounts' remembered and session access, clears the current
tool, and signals other open user tabs to lock. Back/Forward navigation
rechecks access rather than restoring an unlocked tool. This does not log out
another device or erase downloaded/copied content.

The included pages are dummy examples, deliberately public under
`examples/staff/`. Real private tool source must live **outside this repository**.
Only encrypted output belongs here. Before passwords are configured, the two
role pages display a setup message and cannot be unlocked.

## Set passwords and build locally

Requires Python 3 and Node.js 24 LTS. Install the pinned build dependencies:

```sh
npm ci --ignore-scripts
python3 scripts/set_staff_passwords.py
```

The Python command creates a sibling `tools-private` directory with the two
dummy pages on first use. It prompts for and confirms each password with echo
disabled, and passes them to the builder through stdin. They are never saved
or included in command arguments. Use two different, long, unique passphrases.
It also saves derived encryption keys to `~/.config/tvc-tools/build-keys.json`,
outside the repository. The file is created with owner-only read/write
permissions (0600), in a new private directory (0700). These keys can unlock
the tools, so protect them like passwords and never commit or share them.
The password text itself is not saved. Run this setup again when changing
passwords or setting up another machine.

After this one-time setup, rebuild edited tools without entering passwords:

```sh
python3 scripts/rebuild_staff.py
```

This uses the local private keys and checks that they still unlock the current
encrypted pages before changing output. It refuses missing, outdated or
overly permissive key files. Both setup and rebuild only change local files;
publishing remains a separate Git operation. The build will not write keys
inside the public repository or generated output directory.

To see the passwords while typing and confirming them, use:

```sh
python3 scripts/set_staff_passwords.py --show-passwords
```

This explicitly enables visible terminal input; the script still does not save
passwords. Hidden entry remains the default.

Optional arguments: `--source /path/to/private-tools` and `--node /path/to/node`.
On this development machine the command also finds the local, ignored runtime
at `.runtime/node/bin/node`; that runtime and `node_modules` are not published.

The builder uses StatiCrypt 3.5.4 for encryption/decryption. `staff-salts.json`
contains public random salts, **not passwords**. Retain it across rebuilds so
remembered logins continue working when content changes. A password change
requires a fresh login to the newly encrypted content.

Generated files to commit after configuring passwords:

- `technician.html`, `admin.html` and `users.html`: encrypted bundles and login shell.
- `staff-salts.json`: public encryption configuration.
- `staff-account-settings.json` and configured account HTML pages: a generic
  rebuild marker and encrypted company bundles.
- `assets/staticrypt.js` and `assets/staticrypt.LICENSE.txt`: pinned runtime
  and its MIT licence; these are regenerated by the builder.

### Create company logins

With the existing private build keys configured, run:

```sh
python3 scripts/create_company_accounts.py "Company Name"
```

This generates a different random password for each new company, builds a
Technician-only account page and saves the derived key privately for future
rebuilds. Existing role passwords are preserved. Account creation refuses to
replace an existing account or an unrelated page. Generated passwords are
written to a new owner-only handover file under `~/.local/state/tvc-tools/`,
outside both repositories; they are not printed or placed in command arguments.
Give that file to the owner through a private channel. Do not commit it.
For word-based company passphrases, use neutral everyday words (for example,
objects, plants or colours). Do not use insults or negative descriptions.

This command builds locally; publication remains a separate Git operation.
An ordinary `scripts/rebuild_staff.py` rebuild includes every existing company
without requiring its password again. Changing the Admin/Technician passwords
also preserves company access when the private build keys are available.

Preview from this repository with:

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open `http://localhost:8000/users.html` on the same machine. If using SSH from
Windows, forward port 8000 (`ssh -L 8000:127.0.0.1:8000 alex@<host>`) and open
that localhost URL on Windows. Production login requires HTTPS. Opening the
HTML directly from disk is not the supported preview method.

Building changes local files only. Review and commit encrypted output, then
publish through the repository's normal GitHub Pages branch. No automatic
deployment or Pages configuration is added by this change.

## Add a private tool

Edit `tools-private/manifest.json` outside this repository:

```json
{
  "tools": [
    {"id": "example", "title": "Example calculator", "access": "technician", "file": "example.html"}
  ]
}
```

Use `"access": "admin"` for an admin-only tool. Technician tools are included
automatically in the admin bundle, so there is one source file to maintain.
File paths are relative to the private directory. Rebuild with
`python3 scripts/rebuild_staff.py`. Keep a private backup of that directory.

Tools must be self-contained HTML, with their private JavaScript, CSS and data
inline. The builder does not follow or encrypt external asset links. Tools run
in a sandboxed frame with scripts, forms, downloads and dialogs enabled; they
cannot navigate the parent or use its login storage. Tools needing browser
storage, external APIs or additional files need a separate integration check.

## Private training packages

Training authors work in the separate private source repository. Source remains
plain HTML/CSS/JavaScript with one page per module, separate JSON and pictures.
The publisher uses parse5 8.1.1 to package local script/style references and
StatiCrypt to wrap the course descriptor inside each authorised account bundle.
Each course resource is separately encrypted using AES-256-GCM, with authenticated
resource paths. Only encrypted `.bin` files enter `assets/training/` here.
Login does not fetch the course. Opening training loads the requested page and
its scripts/styles; pictures are decrypted as needed, including pictures in JSON.
Named companies without their own results spreadsheet can use the existing
shared Training receiver. Their private host profile sets a fixed `company`,
the shared recording token and `recordingAccount: "training"`. Login and browser
storage retain the company's own account ID; the receiver's technical account
column is `training`, and the company name appears in Master and General reports.
Existing accounts without this setting keep their own recording identity.
Manual PDFs in `pdf/` are also encrypted separately and fetched only when the
download button is clicked. `TrainingHost.assetUrl` accepts pictures and PDFs,
resolves paths relative to the current manual page and returns a typed `blob:`
URL. Authored download links retain their `href` and filename for the page's
download handler. Failed asset requests can be retried; PDFs have a three-minute
request timeout to allow for slower connections.

Optional private-source `access.json` (`version: 1`, `adminOnly: [resource paths]`)
marks resources that require a separate Admin key. Only the Admin account bundle
receives that key; the viewer checks access before fetching. The access list must
include each private page's own scripts/styles. Normal course resources retain
their existing key and cached ciphertext. An unlisted page is kept out of course
navigation and search indexes. Access follows the resource's encryption scope;
unlisted company review pages use the normal course key and require a training
account, while resources marked `adminOnly` require the Admin login.

```sh
python3 scripts/rebuild_staff.py --training-source /private/repo/training/calsis-160 --training-configuration /private/training-host-config.json
```

The host configuration, course keys, recording tokens and build cache stay
outside both repositories. Retain the private build-key file across rebuilds
so unchanged resources reuse their ciphertext. A tools-only rebuild preserves
the existing course descriptor. The builder refuses testing tools and shortened
quizzes; the draft certificate watermark remains an independent source setting.

`assets/training-host.js` supplies the agreed TrainingHost API for navigation,
JSON, pictures, scoped browser storage, company details and attempt submission.
Training pages stay in an opaque sandbox and receive no course or login key.
The parent supplies decrypted resources over a scoped message channel.
Manual links that open a new tab preserve the quiz/certificate; a remembered
login restores automatically there, while a session-only login may need its
password again in the new tab. Attempts are browser/account scoped, not proof
of a person's identity. Storage may be unavailable or cleared.

The results receiver and its installer live in the private repository. Recording
requires a deployed Apps Script `/exec` endpoint and explicit enablement. The
host requires a matching readable receipt before reporting success; failed
saves can be retried without duplicating events. Central recording is not
claimed while configuration is missing. Company reports can contain selected
completed-attempt fields. The master can have a simple Results tab alongside
the full technical Attempts event log. With the refresh triggers installed,
changes to that original log are reflected in generated report views.
Receiver changes require updating the existing Google deployment; a website
build alone does not deploy Apps Script. Keep training sheets Restricted.

For unencrypted local preview, serve the private training directory with a
local HTTP server. Never copy that preview into this public repository. The
same builder can produce a separate encrypted preview using `--output`.

Optional real-browser course checks use a temporary encrypted build:

```sh
TVC_TRAINING_SOURCE=/private/repo/training/calsis-160 python3 -m unittest discover -s tests -p test_training_browser.py -v
```

## Protection boundary

This is shared-password encryption for lightweight user tools, not an account
server. Someone who knows a password can copy the corresponding unlocked
tools. Remembered access grants the same capability to anyone using that
browser profile. All pages under `tvctech.github.io` share an origin, so only
trusted scripts should be published there.

Changing a password protects newly published content. It cannot revoke old
downloads or encrypted revisions still available in public Git history.
Never publish private plaintext even temporarily, and never put passwords or
unlocking values in Git, links, screenshots, logs or chat. `noindex` is a search
hint, not access control.

## Checks

```sh
npm test
```

Build tests verify role separation, admin inclusion of technician content,
absence of plaintext/passwords in output, stable salts, password changes and
private-source path checks, private key permissions, key-based rebuilds and
rejection of stale keys. Browser tests use temporary output and fixture
passwords only, never overwrite the configured site, and exercise both roles,
remembered access across a browser restart, logout across tabs, browser Back,
and disabled persistent storage:

```sh
python3 -m venv /tmp/tvc-tools-tests
/tmp/tvc-tools-tests/bin/python -m pip install playwright
/tmp/tvc-tools-tests/bin/python -m playwright install chromium
/tmp/tvc-tools-tests/bin/python -m unittest discover -s tests -p test_staff_browser.py -v
```

Set `TVC_NODE` or `TVC_CHROMIUM` if executables are outside PATH. For build
details see [StatiCrypt](https://github.com/robinmoisson/staticrypt).


## Frozen staff training and working review

The private distribution file selects `training/calsis-160-frozen/` for staff and
`training/calsis-160/` for Admin and `ss7Senior`. The working package has its own
AES key and resource directory (`calsis-160-working`); staff receive only the
original frozen package/key. The initial frozen snapshot retains its existing
ciphertext. Login remains lazy: no course resources load until a page is opened.

Activate once with `python3 scripts/rebuild_staff.py --training-distribution
/private/repo/training/calsis-160-distribution.json --training-configuration
/private/training-host-config.json` (one shell command). Paths are retained in the
private key file for ordinary rebuilds. The publisher checks the frozen file-tree
fingerprint and retains the accepted fingerprint outside Git. A source PR changing
both the frozen folder and its release record still cannot publish without direct
Alex approval and `--approved-training-revision <exact-new-fingerprint>`. Release
metadata is audit data, not authorisation. Do not use that flag for working PRs.

Senior uses the existing SS7 receiver and company name. Working attempts receive
a `-review` manual-version suffix in existing simplified reports, plus edition
and content fingerprint in raw `quizVersion`; normal frozen version labels stay
unchanged. Historical attempts are not rewritten. The host supplies optional
`TrainingHost.trainingEdition` and `trainingRevision`; source quiz/certificate
code does not need to change. Old canonical training links resolve to the current
account's assigned edition. Private promotion instructions are in the source repo.
