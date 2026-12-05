# Expected result for `sample-photo.jpg`

An invented photo (drawn shapes: a person at a desk, right of centre) for an invented tuition centre. No real
person or business.

**The worst case in this file:** the photo is only 1000 x 750 pixels, smaller than every size Meta recommends, and
the subject is not in the centre.

**Run it as:**

```
python3 scripts/crop_all.py samples/sample-photo.jpg --focus 0.65,0.45 --out ad-sizes
```

## Files and sizes that must hold exactly

| File | Size | Report must say |
|---|---|---|
| `sample-photo-1x1.jpg` | 750 x 750 | WARN smaller than 1080 x 1080, not enlarged |
| `sample-photo-4x5.jpg` | 600 x 750 | WARN smaller than 1440 x 1800, not enlarged (it meets Meta's minimum exactly) |
| `sample-photo-9x16.jpg` | 422 x 750 | WARN not enlarged; **TOO SMALL** (under 500 wide); CHECK (keeps 42% of the photo) |
| `sample-photo-1.91x1.jpg` | 1000 x 524 | WARN smaller than 1200 x 628, not enlarged |
| `preview.png` | all four side by side, red bands on 9x16 | |
| `report.txt` | the same text the script printed | |

Crop boxes in the source (left, top, right, bottom): 1x1 `(250, 0, 1000, 750)` (pushed back from the right edge),
4x5 `(350, 0, 950, 750)`, 9x16 `(439, 0, 861, 750)`, 1.91x1 `(0, 76, 1000, 600)`.

## Lines that must hold in every run

1. No output is larger than its crop from the source (nothing is enlarged).
2. Every output's ratio is within 1% of its target.
3. The reply tells the owner plainly that the 9:16 version is below Meta's minimum and a bigger photo is needed for
   Stories and Reels, and that the other three will work but are below the recommended size.
4. The person (the figure) is inside every crop. In the 9:16 preview, their head is below the top red band.
5. Nothing is uploaded.

With a big enough photo (for example 4000 x 3000) the same run gives 1080 x 1080, 1440 x 1800, 1440 x 2560 and
1200 x 628 with no warnings except the CHECK on how much the 9:16 crop keeps.
