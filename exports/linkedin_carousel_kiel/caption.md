# LinkedIn post

Upload `gaia_dr4_kiel_carousel.pdf` as a document. Document title: **2.3 million stars. Two shapes mislead**

## Caption

The boldest shape in this plot holds 0.3% of the stars.

I plotted 2.3 million stars from Gaia DR4, the European Space Agency's latest star catalogue, by the temperature and surface gravity its software estimated for each one. Two shapes jumped out: a red block and a blue streak.

Neither is what it seems:
→ The block looks huge because a few thousand scattered dots can fill a lot of space. Its stars sit mostly in the dusty disc of the Milky Way, where temperatures are easy to get wrong.
→ The streak is almost all white dwarfs, tiny dense stars that the software labelled as giants.

The part I'd pass on to anyone working with model outputs: the software's own error bars didn't flag the block. They were as small there as for ordinary stars. It took other data to spot the problem.

And cleaning up has a price. My filters removed 90% of the block and 99% of the streak, along with more than half of the whole sample.

The code is open: https://github.com/astr400/gaia-data-science

What's the most convincing plot that ever fooled you?

Data: ESA/Gaia/DPAC, Gaia DR4.

#Gaia #Astronomy #DataScience #DataVisualization #OpenScience

## Alt text (single-image version, `slide_1.png`)

Scatter plot of 2.3 million stars on a dark background, hotter stars on the left and stars with weaker surface gravity at the top. Colour runs from blue for few metals to red for many. A band of ordinary stars runs along the bottom and a branch of giants rises to the upper right. Two dashed boxes mark a red block and a small blue streak on the left.
