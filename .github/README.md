# OpenSlides – Green Edition

**OpenSlides for digital assemblies, extended with features for party conferences and member meetings of Bündnis 90/Die Grünen (the German Green Party).**

[OpenSlides](https://openslides.com) is a free web application for running assemblies: agenda, motions, elections, votes, speaker lists and projectors. This repository contains the full source code of OpenSlides **4.3.9** plus our own features, fixes and tools. It is not an official OpenSlides release.

![Two motions shown side by side on the projector](../gruene/docs/images/motion-comparison.webp)

## What is different from OpenSlides?

### Speaker lists

- **Individual speaking time:** give one person more or less time than the others.
- **Speech boxes:** people enter a box, and the chair draws speakers at random. An optional second box for women is drawn alternately.

![Speaker list with a box for women and an open box](../gruene/docs/images/speech-boxes.webp)

### Motions

- **Motions from bodies:** submit a motion for a board or working group, with the date of its decision and contact details.
- **E-mail about new motions** to admins and chosen groups.

### Projector

- **Best fit:** the projector picks the largest zoom at which the whole motion fits.
- **Side by side:** show two motions next to each other.
- **Interactive projector:** people can scroll, zoom and mark lines in their own browser. The screen in the hall does not change.

### Elections and votes

- **Applications:** candidates apply inside OpenSlides with texts, a picture and PDF files. Admins choose the fields.
- **Women's vote:** only women in the eligible groups can vote.
- **Voting card:** delegates hand their vote to a substitute from their own local branch and can take it back. A minimum share of women can be enforced.

### Participants

- **Sherpa import:** adds and removes participants automatically, based on groups in the party's member database Sherpa.
- **Committee admins from Sherpa roles**, kept up to date automatically.
- **Add people by their GrünesNetz name**, the party's login name.

### Organisation

- **Custom pages** in the menu, for example directions, a programme or sponsors.
- **AI interface (MCP):** superadmins can let an assistant such as Claude read and manage meetings. It is off by default, can be limited to reading, and can never vote or change passwords.

### Fixed bugs

- The countdown returns to the right time after interposed questions and short interventions.
- An interrupted speech ends properly when the next person is called.
- Umlauts in long e-mail subjects arrive correctly.
- Later OpenSlides database updates still run alongside our own.

Every feature is explained step by step in [Own features and fixes](../gruene/docs/05-eigene-funktionen.md) (in German).

## Do I need access to Sherpa or GrünesNetz?

No. Without a connection, those functions stay hidden and everything else works. The test setup uses invented member data, so you can try them safely.

## Try it out

The easiest way is a virtual machine on your own computer, for example with [Multipass](https://canonical.com/multipass). Plan for 4 CPU cores, 8 GB of memory and 60 GB of disk space.

1. Create the machine:

   ```bash
   curl -fsSL -o cloud-init.yaml https://raw.githubusercontent.com/Emlebentommy/openslides-gruene-weiterentwicklung/main/gruene/vm/cloud-init.yaml
   multipass launch 24.04 --name openslides --cpus 4 --memory 8G --disk 60G --timeout 1800 --cloud-init cloud-init.yaml
   ```

   In Windows PowerShell, type `curl.exe` instead of `curl`.

2. Start OpenSlides inside it. The first start takes a while because the changed services are built:

   ```bash
   multipass shell openslides
   cd ~/openslides-gruene-weiterentwicklung
   gruene/scripts/instanz.sh start
   ```

3. Open `https://<IP of the machine>:8000`. `multipass info openslides` shows the IP address. Your browser warns once about the self-signed certificate.

4. Log in as `superadmin`. `gruene/scripts/instanz.sh passwort` shows the password.

## Guides

The guides are in German.

| Guide | Topic |
|---|---|
| [1. Set up the machine](../gruene/docs/01-vm-einrichten.md) | Multipass, VirtualBox or Hyper-V, access by SSH |
| [2. Run OpenSlides](../gruene/docs/02-openslides-betreiben.md) | Start, stop, settings, backups |
| [3. Develop](../gruene/docs/03-weiterentwickeln.md) | Workflow, building and testing |
| [4. Update OpenSlides](../gruene/docs/04-upstream-aktualisieren.md) | Take over official releases without losing changes |
| [5. Own features and fixes](../gruene/docs/05-eigene-funktionen.md) | Everything this version adds |
| [6. Test instance on Dokploy](../gruene/docs/06-dokploy.md) | Run on a Dokploy server, build and roll out images |

## How is the repository organised?

OpenSlides normally keeps each service in its own repository. Here they are all in one, so a change to several services fits into one pull request.

| Path | Contents |
|---|---|
| `gruene/` | Our tools and guides |
| `openslides-client/` | Web interface (Angular) |
| `openslides-backend/` | Actions, permissions and data (Python) |
| `openslides-*-service/` | Login, live updates, voting, files, projector, search and notifications |
| `lib/openslides-go/` | Shared library of the Go services |

| Branch | Contents |
|---|---|
| `main` | OpenSlides plus our changes |
| `upstream` | Unchanged official OpenSlides releases |
| `feature/…` | Single changes before they are merged |

Changes to original code are marked with `GRUENE:` comments.

## License

[MIT License](../LICENSE), like OpenSlides.

## Credits

- **Original project:** [OpenSlides](https://github.com/OpenSlides/OpenSlides) by its [many authors](../AUTHORS). The [original README](../README.md) is included.
- **Extensions:** [Emlebentommy](https://github.com/Emlebentommy), developed with Claude

Please don't report problems with the added features to the OpenSlides team.
