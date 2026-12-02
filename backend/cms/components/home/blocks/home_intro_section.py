from wagtail import blocks


class HomeIntroSection(blocks.StructBlock):
    pretitle = blocks.CharBlock(required=False)
    title = blocks.CharBlock(required=False)
    subtitle = blocks.CharBlock(required=False, default="")

    class Meta:
        label = "Homepage: Intro section"
        icon = "crosshairs"
