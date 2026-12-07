# The owner's voice

The published video is narrated by the owner, not by a synthetic voice. The synthetic voice is a stand-in while the script and picture are being written: it lets the owner review a draft, and it is what he listens to before recording each scene. Nothing with the synthetic voice in it is uploaded or published.

Deeds #1 to #3 were first published with the synthetic voice and then redone this way. From Deed #4 on, do it this way the first time.

## What you need

- The owner's voice booth app, a small local web app in his private `voice-booth` repository. Ask where it is checked out if it is not obvious; do not clone a second copy. Its README is the reference for everything below.
- The booth's media folder and a free local port. The booth prints its media folder when it starts, and its README says how it is chosen; `<media>` below means that folder. If the default port is taken, `booth.env` beside the app sets another.
- `ffmpeg` and `ffprobe`.

Recording uses the owner's microphone. Start the booth and hand it over; never start a recording yourself.

## The steps

1. **Draft cut.** Build the cut as [README.md](README.md) describes, with the synthetic reference voice and captions burned in (`python3 render.py N`). Open it locally for the owner. He is approving the picture, the order and the words, not the voice. Revise and re-render until he is happy with those.

2. **Take the synthetic voice out of the words and the picture.** Before anything goes to the booth, check that no script line, card, caption or diagram says the narration is synthetic, and that the script is something a person would say aloud. Search each scene's `script` and card `lines` for "synthetic" and the voice engine's name. Leave the manifest's top-level `voice` block alone: it describes the reference voice. If the draft had such a line for review, remove it from the script, the card, the captions and the planned upload description together, then synthesise that scene's reference again so its captions match.

3. **Render the clean picture.** `python3 render.py N clean` writes `renders/demo-vN-clean.mp4` (no captions) and `receipts/demo-vN-clean-segments.json` (each scene's exact length in frames).

4. **Import it into the booth.** From the booth's folder:

   ```sh
   python3 import_package.py --id deed-NN --title "The Solana Deeds #NN: ..." \
       --video    CUT/renders/demo-vN-clean.mp4 \
       --manifest CUT/manifest.json \
       --narration CUT/narration-v1.json \
       --segments CUT/receipts/demo-vN-clean-segments.json
   ```

   This cuts one silent clip per scene on exact frames and copies each scene's reference audio. Audio paths in `narration-v1.json` are read relative to that file. To swap in a corrected picture or script later, run it again with `--replace`: takes and choices are kept, and it refuses if a scene that already has a take would disappear.

5. **Hand over.** Start the booth (`./start`), check all scenes list with no missing clip or reference, and tell the owner it is ready and at what address. For each scene he reads the script, hears the reference, records, compares the picture with either voice, and keeps a take. He can stop and come back; takes and choices are saved as he goes. Then he presses "Assemble the final cut". His takes are in the booth's own `takes/<video>/<scene>/` folder. Before telling him that nothing has been recorded, or changing a cut on that belief, list that folder.

6. **Check the cut he assembled.** It is `<media>/deed-NN/renders/deed-NN-voice-vKK.mp4`, with a `.srt` and a `.json` record beside it. Before calling it publishable:
   - The record's `reference` and `undecided` lists are empty. A cut that still uses the reference voice for any scene is a mixed cut: it presents a synthetic voice with nothing saying so, and it must not be uploaded.
   - Full decode with no errors; frame count equals the scene lengths in the record; loudness near -16 LUFS.
   - Captions: at most two lines, nothing about a synthetic voice. Inside each scene the caption times were spread over the owner's speech, not matched to his words, and the text is still the script.
   - Record the file's SHA-256.

   **Then listen by transcription.** You cannot hear the take, but you can transcribe the assembled cut on the machine with word times; nothing leaves it and the takes are not touched. `transcribe.py CUT.mp4 words.json` does it; its first lines give the pinned command. Use the transcript three ways:
   - Compare his words with each scene's script. Numerals and odd spellings are the transcriber's; added, dropped or reworded phrases are his. Where he reworded a scene, put what he said to him for confirmation, since the transcriber mishears, and then make it that scene's caption text. Keep the confirmed wording as `said.json`, one entry per scene id.
   - Place each caption on the word it starts with. The booth maps a caption's time in the reference narration onto his speech, so each word time is converted back through that scene's speech span before it is written into `<media>/deed-NN/package.json`. `place_captions.py` does this from the package, the record of the cut you transcribed, `words.json` and `said.json`. Write to a new file with `--out` and read its report first; `--in-place` then writes the package and keeps a copy of the file from before. It refuses when the files are not from the same assembly or when under half of a scene's confirmed words were heard. Run it before any `--replace` import, which rewrites the package.
   - Compare when he says each thing with when the picture shows it, for every timed change in an animated scene or a replay card. Re-time a scene whose picture trails his words.

   **Transcribe scene by scene.** Added after Deed #9. A transcript of the whole file can drop seconds of clear speech with no sign, and time a stray word in the gap. There the owner was asked to confirm a wording built on such a transcript, and confirmed it. Cut the assembled cut's sound at the record's scene boundaries, transcribe each piece, and move each piece's word times to its place in the cut. If two heard words are more than a second apart, check whether the sound between them is silent before believing the gap.

   **Numbers.** Where the captions spell numbers out and the transcriber writes digits, `place_captions.py` matches too few words: it can refuse a scene, or start a caption that opens with a number seconds early. Give it a copy of the word list in which each digit token is respelled as the owner confirmed it, keeping the token's own start and end, with a note beside it listing every change. Keep the transcript as it was heard.

   **How to compare words with picture.** Transcribe the reference cut the same way. For every sentence that triggers a reveal, take the time the reference voice starts it and the time he does, both from the start of the scene. `voice_hits.py` does this from the two transcripts and prints every sentence's difference. Redraw a scene to his times when any reveal is more than a second out, in either direction: a picture that runs ahead gives the line away. The script writes those scenes to `voice-hits.json`; give each a new take number in the manifest, and `animate.cjs` draws it to his times. A scene where he left a sentence out is printed as "not heard" and left for you to decide. Scene lengths do not change, so the booth takes the new picture with `--replace`; place the captions again afterwards.

   Assemble again from the choices he has already made, never from choices he has not, and check the new file the same way. Its audio should be identical to the one before.

   Say plainly what you did not check: how the narration sounds, and any scene whose words he has not confirmed.

7. **Approval.** The owner watches the assembled cut and approves that exact file. The approval attaches to its SHA-256. If he re-records a scene and assembles again, that is a new file and a new approval.

   **Music, if he chose any, goes in after the captions.** Mix it under the captioned cut's sound at a fixed level, about 14 dB under his voice, without processing his track. Check that the mix with the music taken back out equals his track, that the picture is identical frame for frame, and that the loudness is near -16 LUFS. That is a new file: report its SHA-256, and it is the one he approves.

8. **Upload and publish** as [README.md](README.md) and [PLAYBOOK.md](../PLAYBOOK.md) step 7 describe.

9. **Evidence.** Copy the approved cut, its captions and its assembly record into `docs/evidence/video/` with the manifest and scripts that made the picture. The evidence page says the narration is the owner's own recorded voice, names the tool only as the reference used while recording, and lists what is replayed or illustrated. The owner's raw takes stay on his machine: never commit or upload them.

## Rules

- The microphone is the owner's to start, every time.
- Never present a synthetic voice as a person, and never label a person's recording as synthetic. The card, the script, the captions, the upload settings and the description must all agree with what is actually heard.
- The booth's picture box is a preview. If something looks cropped there, check the clip itself before changing the render.
- Do not edit a take, and do not assemble on the owner's behalf from choices he has not made.
