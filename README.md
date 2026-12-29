# X-Ray 3D

A 3D X-ray of the human body that you can turn, slice and peel layer by layer. It starts with the normal film, then shows the abnormal one beside it. Made for medical students, doctors and patient education.

**Open the app: https://syaifularis.github.io/xray-3d/**

## Install

| Device | How |
|---|---|
| iPhone / iPad | Open the link in Safari, tap Share, choose Add to Home Screen |
| Android | Open in Chrome, ⋮ menu, Install app |
| Windows | Open in Edge or Chrome, click the install icon in the address bar |

After it has been opened once online, the app works without internet.

## What is inside

- 13 regions, each starting with a normal film and a reading checklist
- 30 abnormal cases with a normal / abnormal slider, marked findings, and notes for the patient and the clinician
- Layers: skin and fat, muscles, lungs, heart, digestive organs, kidneys and bladder, brain, bones
- Slice from front to back, add contrast (angiogram, barium, urogram), change brightness and contrast
- Movement: turn to any projection, breathing, heartbeat, elbow and knee bending
- Tap the film to list every structure the beam crosses, with its thickness
- Real, openly licensed films from Wikimedia Commons
- A quiz that can also show a normal film
- English by default. The BM button switches to Bahasa Melayu.

## How the film is made

For every pixel the app adds up how much of each tissue the beam crosses and applies the Beer–Lambert law, then exposes the result like a film. The tissue values are chosen so that teaching points are easy to see. They are not measured patient values. The beam is parallel, so there is no heart magnification as on a real AP film.

## Limits

- **For education only. Not for diagnosis.** The clinical notes need specialist review before official use.
- The model is one adult male. Abnormal cases are modelled, not scanned from patients.
- Fine lung vessels and bowel gas are generated, because the source model does not include them.

## Direct links

`#dada` opens a region and `#pneumonia` opens a case. Regions: badan, dada, perut, kepala, leher, belakang, bahu, lengan, tangan, pelvis, lutut, betis, kaki. Case codes are the keys in `src/klinik.js`.

## Editing

- `src/klinik.js`: regions, checklists, cases, notes and the list of real films
- `tools/`: rebuilds the 3D data from the [Anatomy 3D](https://github.com/SyaifulAris/anatomi-3d) model (`01_buka.mjs`, `02_bina.py`, `03_mampat.mjs`), and `semak.py` checks every case

Every change to `main` is published automatically by GitHub Actions.

## Sources and licence

- 3D model: [Z-Anatomy](https://github.com/Z-Anatomy/Models-of-human-anatomy) (Gauthier Kervyn, Marcin Zielinski), CC BY-SA 4.0, based on *BodyParts3D, © The Database Center for Life Science*, CC BY-SA 2.1 Japan. Changes: meshes closed into solids, tissue values added, and abnormal cases built.
- Real films: Wikimedia Commons, resized copies in `public/filem` (made by `tools/filem.mjs`). Each film names its author and licence in the app and links to its page.

This project is shared under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
