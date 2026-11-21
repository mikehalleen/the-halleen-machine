# Thumbnails

A YouTube thumbnail for a project's video, made when the user asks for one ("make a
thumbnail", "thumbnail for this one"). These are for **content channels**, the ones that
show what THM made (a show, a short, an ad), so the picture is the project's own work, never
the app. The upload does not send a thumbnail: you make the file, hand it over in the
project, and the user sets it in YouTube Studio.

## Make it

1. **Pick the background from the project.** The best frame of the video's export
   (`file m_... --out`, then `--at` seconds into it), or a passed still or keyframe in one of
   its bins. Look at the frames first (a contact sheet) and pick the one where the hero is
   clear, faces read, and the moment says what the video is: the fire, the cape, the
   gummy worm, not a transition. Never a frame you have not looked at.
2. **Write the words.** Two to five words, big; it is the hook, not the title repeated. A
   short subtitle line is optional. Take them from the post's title when the user has one,
   shortened.
3. **Style it for the channel.** Content channels are not the THM explainer template (orange
   Poppins on UI screenshots); each channel has its own look:
   - Check what this project posts to (`publish check`) and whether a project rule already
     sets a thumbnail style. If it does, use it exactly.
   - Otherwise pick for the audience: a kids' toy show wants a rounded, playful face
     (`comicbd`, bright yellow or lime with a thick black outline); a punchy short wants a
     condensed heavy face (`impact`, yellow or white); a polished ad wants a clean geometric
     one (`gothamblack`). Choose a colour that is in the picture or fights it on purpose
     (orange over a cool kitchen); never one that sinks into the background.
   - `python scripts/thumbnail.py --list-fonts` lists the fonts on this machine. Use only
     those; never install one.
4. **Render** with `scripts/thumbnail.py` (beside this file), writing into your scratchpad:

   ```
   python scripts/thumbnail.py --bg export.mp4 --at 8.5 --title "SUPER REXY|TO THE|RESCUE!" \
       --font impact --color ffd400 --out thumb-super-rexy-v1.png
   ```

   - 1280x720 by default (YouTube's size). A vertical source goes in with `--fit side`
     (the default when the source is tall): the sharp picture on one side (`--side
     left|right`, `--zoom` to go tighter, `--focus x,y` to aim), a blurred fill behind, the
     text on the free side.
   - `--fit cover` crops the source to fill the frame; with a vertical source that keeps
     only a band of it, so aim it with `--focus` and check the hero is still whole.
   - `|` breaks lines, the text sizes itself to its space, the outline scales with it.
     `--sub`, `--sub-color`, `--sub-font`, `--box` (backing boxes), `--darken 0.5` (dims
     the background behind the text), `--text-area x,y,w,h`, `--align`, `--valign`.
   - Never stretch: the script only crops. Never put text over the hero's face.
5. **QC it yourself.** Open the PNG and look: the words are readable at a glance, nothing
   cut off, the hero's face is clear, no text on the face. Then look at it again at phone
   size (resize to 320x180) because that is where it gets judged.

## Hand it over

- Put it in the project's **Thumbnails** bin (make it once with `create_bin`, `shot` false,
  tags `["thumbnail"]`, then look its id up with `--json project`). Never in the export bin:
  a new image there can become that bin's current media and get in the way of `publish new`.
- `upload thumb.png --bin <thumbnails bin> --from <the media the background came from>
  --note "thumbnail for <video>: frame at 8.5 s, impact, yellow"`, then `post --attach <the
  new media>` with one line on the choices (frame, font, colour) and that it is theirs to
  download and set in Studio. When there is a draft post for the video, also `publish set
  <post> --thumbnail <media>` so the record shows which one goes with it.
- Offer two or three versions in the first round when the channel has no style yet (a
  different frame, font or colour each), one post with all of them attached. After that,
  change exactly what the note asks and nothing else; each round is a new file, named
  `-v2`, `-v3`.
- When the user picks one, record the style as a project rule (`add_project_rule`, kind
  `other`: "Thumbnails: impact, yellow ffd400, black outline, picture right, 2-4 words") so
  the next video on the channel matches without asking.
