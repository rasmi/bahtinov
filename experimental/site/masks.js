// The list of masks. app.js puts them in groups, see GROUPS there.
//
// To add a mask:
// 1. Add one entry below.
// 2. Add the pictures, named after the entry's id:
//      masks/ID.png    the slots, white on black, 280 x 280 pixels
//      star/ID/*.webp  the bright star: 11 files of 1000 x 1000 pixels, 0.webp to 100.webp,
//                      from 0 to +100 um out of focus in steps of 10 um
//      frames/ID.webp  the fainter star: 41 pictures of 96 x 96 pixels, stacked top to
//                      bottom, from -200 to +200 um in steps of 10 um
//      thumbs/ID.webp  the small pictures in the list, made from star/ID
//    If the mask is in STRIPS in experimental/figures.py, these commands make them:
//      uv run experimental/site/make_frames.py ID
//      uv run experimental/field.py web ID
//      uv run experimental/site/make_thumbs.py ID
//
// What an entry holds:
//   id        the name of the picture files, also used in links
//   name      the name people see
//   isNew     true for an experimental design, false for a well-known mask
//   eye       the score by eye
//   software  the score by software
//   text      the description
//   live      optional: how the Simulate mode draws the mask. First the family (see
//             FAMILIES in simulate.js), then the starting values of its settings in sim.js.
//             Without it, the mask can't be changed there.
const MASKS = [
  {id: "dark_lines", name: "Dark lines", isNew: true, eye: "36 µm", software: "0.85 µm",
    live: ["dark_lines", 2.5, 0.85, 0.1, 16],
    text: "For bright stars. Each long arm is a wide band of light with two narrow dark gaps in it. In focus, the two gaps look the same. Out of focus, one gap closes and disappears, and the other opens and gets darker. The arms are dimmer than with other masks, so it needs a very bright star."},
  {id: "close_dark_lines", name: "Close dark lines", isNew: true, eye: "more than 90 µm", software: "1.14 µm",
    live: ["dark_lines", 1.25, 0.85, 0.15, 16],
    text: "Dark lines in a band of light that is half as wide. The arms are twice as bright, and the two dark gaps are closer together. In focus, the two gaps look the same. Out of focus, one closes and the other opens."},
  {id: "bold_dark_lines", name: "Bold dark lines", isNew: true, eye: "71 µm", software: "0.90 µm",
    live: ["dark_lines", 1.7, 0.85, 0.4, 16],
    text: "Dark lines with wider gaps. The two gaps are easy to see, also in focus. Out of focus, one becomes thin and the other becomes thick, but neither disappears after a small change."},
  {id: "four_dark_lines", name: "Four dark lines", isNew: true, eye: "more than 90 µm", software: "1.32 µm",
    text: "Dark lines with four dark gaps next to each other. In focus, all four look nearly the same. Out of focus, the first and third get darker, and the second and fourth disappear. In the other direction, the order is reversed."},
  {id: "vanishing_lines", name: "Vanishing lines", isNew: true, eye: "more than 90 µm", software: "1.20 µm",
    live: ["dark_lines", 1.25, 0.85, -0.03, 16],
    text: "Dark lines without gaps. In focus, each long arm is an almost even band of light. Out of focus, a dark line appears on one side and a bright line on the other. Turn the focus until both lines disappear."},
  {id: "six_degree", name: "6° Bahtinov", isNew: true, eye: "38 µm", software: "0.59 µm",
    live: ["bahtinov", 6, 0.85, 1, 24],
    text: "You read it like a Bahtinov. The outer lines are 6° from the middle line instead of 18°, so the gaps are three times smaller. A closed strip down the middle of the mask makes the lines move about 20 % further."},
  {id: "five_lines", name: "Five lines", isNew: true, eye: "27 µm", software: "0.63 µm",
    text: "Five lines, 6° apart, with four gaps next to each other. In focus, the left and right sides match. Out of focus, they become wide, narrow, wide, narrow. In the other direction, the order is reversed."},
  {id: "twin_lines", name: "Twin lines", isNew: true, eye: "more than 90 µm", software: "1.55 µm",
    live: ["carey", 1.5, 1.275, 0.4],
    text: "For bright stars. Each long arm is two lines, right next to each other. In focus, the two lines look the same. Out of focus, one becomes thin and bright, and the one next to it becomes wide and dim. It is a Carey mask with very small angles."},
  {id: "close_carey", name: "Close Carey", isNew: true, eye: "77 µm", software: "1.13 µm",
    live: ["carey", 8, 1.275, 0.6],
    text: "For bright stars. A Carey mask whose two X shapes are only 0.6° apart, so they look like one X. In focus, all four arms look the same. Out of focus, the two arms on one side become thin and bright, and the two on the other side become wide and dim."},
  {id: "narrow", name: "Narrow Bahtinov", isNew: true, eye: "more than 90 µm", software: "1.05 µm",
    live: ["bahtinov", 2, 1.275, 1, 2.6],
    text: "For bright stars. You read it like a Bahtinov, but the outer lines are only 2° from the middle line. The gaps are small, so the same movement changes them about ten times as much in percent."},
  {id: "four_lines", name: "Four lines", isNew: true, eye: "more than 90 µm", software: "0.98 µm",
    live: ["four_lines", 2, 1.275],
    text: "For bright stars. Four lines at equal distances. Out of focus in one direction, they move into two pairs. In the other direction, the middle two move together and the outer two move away."},
  {id: "trifork", name: "Trifork", isNew: true, eye: "16 µm", software: "0.47 µm",
    live: ["fork", 3.5, 1.275, 6],
    text: "The mask has six sections, with slots tilted 3.5° left and right in turn. This gives six arms, each made of two lines. Out of focus, the two lines join in every second arm. The joined arms make a Y, which points up in one direction and down in the other."},
  {id: "longfork", name: "Long-arm Trifork", isNew: true, eye: "51 µm", software: "0.87 µm",
    live: ["fork", 1, 1.275, 6],
    text: "A Trifork with the slots tilted only 1°. The two lines in each arm stay close together further from the star. It is meant for bright stars and works less well on faint ones."},
  {id: "ten_arms", name: "Ten arms", isNew: true, eye: "16 µm", software: "0.48 µm",
    live: ["fork", 4, 1.275, 10],
    text: "A Trifork with ten sections. It scores the same as the Trifork, but each arm is dimmer and there is more to look at."},
  {id: "trifork_arcs", name: "Curved Trifork", isNew: true, eye: "18 µm", software: "0.51 µm",
    text: "A Trifork with curved slots. It is no better than the one with straight slots."},
  {id: "fork_cross", name: "Fork cross", isNew: true, eye: "18 µm", software: "0.48 µm",
    live: ["fork_cross", 3, 1.275],
    text: "Four arms, each made of two lines. Out of focus, the lines join in two arms that are next to each other."},
  {id: "scissors", name: "Scissors", isNew: true, eye: "29 µm", software: "0.54 µm",
    live: ["fork", 3, 1.7, 2],
    text: "One arm above the star and one below, each made of two lines. Out of focus, the lines join at one end and spread apart at the other."},
  {id: "triangle", name: "Triangle", isNew: true, eye: "31 µm", software: "0.45 µm",
    text: "Three lines cross at the star. Out of focus, they no longer meet at one point and form a small triangle."},
  {id: "zipper_cross", name: "Zipper cross", isNew: true, eye: "39 µm", software: "0.45 µm",
    text: "Two Zippers, one vertical and one horizontal."},
  {id: "arc", name: "Arcs", isNew: true, eye: "44 µm", software: "0.63 µm",
    live: ["arcs", 600, 1.7],
    text: "All the slots are curved. Out of focus, the line gets thinner on one side of the star and wider on the other."},
  {id: "zipper", name: "Zipper", isNew: true, eye: "50 µm", software: "0.53 µm",
    live: ["zipper", 2.55],
    text: "Both halves of the mask draw dashes along the same line. Out of focus, the dashes from each half move in opposite directions and no longer line up."},
  {id: "chevron", name: "Chevron", isNew: true, eye: "78 µm", software: "1.14 µm",
    text: "The slots are V-shaped. The pattern hardly changes when the focus is off."},
  {id: "seagull", name: "Seagull", isNew: true, eye: "more than 90 µm", software: "1.18 µm",
    text: "The slots spread out like a fan. The pattern is too blurry to judge."},
  {id: "bead", name: "Bead on a wire", isNew: true, eye: "no score", software: "0.48 µm",
    live: ["bead", 1.7],
    text: "Half of the mask has slots and half is open. In focus, the star sits exactly on the line. The change is very close to the star, and the formula for the score ignores that area."},
  {id: "bead_cross", name: "Bead cross", isNew: true, eye: "no score", software: "0.49 µm",
    text: "Like Bead on a wire, but with a vertical and a horizontal line."},
  {id: "spiral", name: "Spiral", isNew: true, eye: "can't show direction", software: "can't show direction",
    text: "Doesn't work. The picture is the same in both directions, so you can't tell which way to turn the focuser."},
  {id: "arc_s", name: "S-arcs", isNew: true, eye: "can't show direction", software: "can't show direction",
    text: "Doesn't work, for the same reason as the Spiral."},
  {id: "sunburst", name: "Sunburst", isNew: true, eye: "can't show direction", software: "can't show direction",
    text: "Doesn't work, for the same reason as the Spiral."},
  {id: "known_tri_bahtinov", name: "Tri-Bahtinov", isNew: false, eye: "28 µm", software: "0.44 µm",
    live: ["tri_bahtinov", 18, 1.7],
    text: "Three Bahtinov masks combined in one. It is mainly used to align a telescope's mirrors."},
  {id: "known_ymask", name: "Y-mask", isNew: false, eye: "23 µm", software: "1.22 µm",
    text: "Three bars and no slots, designed by Chris Lord. The change is close to the star, so its score depends on how much glare there is. With more glare it scores 41 µm."},
  {id: "known_bahtinov", name: "Bahtinov", isNew: false, eye: "70 µm", software: "0.50 µm",
    live: ["bahtinov", 18, 1.7, 0.75, 2.6],
    text: "Makes three lines. In focus, the middle line is exactly halfway between the other two. The tilted slots are narrower than the straight ones here. With equal slots, it scores 52 µm by eye."},
  {id: "known_carey", name: "Carey", isNew: false, eye: "79 µm", software: "1.16 µm",
    text: "Makes two X shapes. In focus, they line up."},
  {id: "known_hartmann3", name: "3-hole Hartmann", isNew: false, eye: "more than 90 µm", software: "35 µm",
    text: "Three round holes. Out of focus you see three stars, and in focus they become one."},
];
