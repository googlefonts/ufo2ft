import logging
import math

import fontTools.designspaceLib as designspaceLib
import pytest
from fontTools.pens.recordingPen import RecordingPen

import ufo2ft.instantiator
from ufo2ft.util import openFont, openFontFactory


def test_interpolation_weight_width_class(ufo_module, data_dir):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "MutatorSans" / "MutatorSans.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace, round_geometry=True
    )

    for instance in designspace.instances:
        instance.font = generator.generate_instance(instance)

    # LightCondensed
    font = designspace.instances[0].font
    assert font.info.openTypeOS2WeightClass == 1
    assert font.info.openTypeOS2WidthClass == 1

    # BoldCondensed
    font = designspace.instances[1].font
    assert font.info.openTypeOS2WeightClass == 1000
    assert font.info.openTypeOS2WidthClass == 1

    # LightWide
    font = designspace.instances[2].font
    assert font.info.openTypeOS2WeightClass == 1
    assert font.info.openTypeOS2WidthClass == 9

    # BoldWide
    font = designspace.instances[3].font
    assert font.info.openTypeOS2WeightClass == 1000
    assert font.info.openTypeOS2WidthClass == 9

    # Medium_Narrow_I
    font = designspace.instances[4].font
    assert font.info.openTypeOS2WeightClass == 500
    assert font.info.openTypeOS2WidthClass == 9

    # Medium_Wide_I
    font = designspace.instances[5].font
    assert font.info.openTypeOS2WeightClass == 500
    assert font.info.openTypeOS2WidthClass == 9

    # Two
    font = designspace.instances[6].font
    assert font.info.openTypeOS2WeightClass == 1000
    assert font.info.openTypeOS2WidthClass == 9

    # One
    font = designspace.instances[7].font
    assert font.info.openTypeOS2WeightClass == 500
    assert font.info.openTypeOS2WidthClass == 9


def test_default_groups_only(ufo_module, data_dir, caplog):
    """Test that only the default source's groups end up in instances."""

    d = designspaceLib.DesignSpaceDocument()
    d.addAxisDescriptor(
        name="Weight", tag="wght", minimum=300, default=300, maximum=900
    )
    d.addSourceDescriptor(location={"Weight": 300}, font=ufo_module.Font())
    d.addSourceDescriptor(location={"Weight": 900}, font=ufo_module.Font())
    d.addInstanceDescriptor(styleName="2", location={"Weight": 400})

    d.sources[0].font.groups["public.kern1.GRK_alpha_alt_LC_1ST"] = [
        "alpha.alt",
        "alphatonos.alt",
    ]
    d.sources[1].font.groups["public.kern1.GRK_alpha_LC_1ST"] = [
        "alpha.alt",
        "alphatonos.alt",
    ]

    generator = ufo2ft.instantiator.Instantiator.from_designspace(d)
    assert "contains different groups than the default source" in caplog.text

    instance = generator.generate_instance(d.instances[0])
    assert instance.groups == {
        "public.kern1.GRK_alpha_alt_LC_1ST": ["alpha.alt", "alphatonos.alt"]
    }


def test_default_groups_only2(ufo_module, data_dir, caplog):
    """Test that the group difference warning is not triggered if non-default
    source groups are empty."""

    d = designspaceLib.DesignSpaceDocument()
    d.addAxisDescriptor(
        name="Weight", tag="wght", minimum=300, default=300, maximum=900
    )
    d.addSourceDescriptor(location={"Weight": 300}, font=ufo_module.Font())
    d.addSourceDescriptor(location={"Weight": 900}, font=ufo_module.Font())
    d.addInstanceDescriptor(styleName="2", location={"Weight": 400})

    d.sources[0].font.groups["public.kern1.GRK_alpha_alt_LC_1ST"] = [
        "alpha.alt",
        "alphatonos.alt",
    ]

    generator = ufo2ft.instantiator.Instantiator.from_designspace(d)
    assert "contains different groups than the default source" not in caplog.text

    instance = generator.generate_instance(d.instances[0])
    assert instance.groups == {
        "public.kern1.GRK_alpha_alt_LC_1ST": ["alpha.alt", "alphatonos.alt"]
    }


def test_interpolation_no_rounding(ufo_module, data_dir):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "MutatorSans" / "MutatorSans.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    designspace.instances[4].location = {"weight": 123.456, "width": 789.123}
    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace, round_geometry=False
    )

    instance_font = generator.generate_instance(designspace.instances[4])
    assert isinstance(instance_font.info.ascender, float)
    assert isinstance(instance_font.kerning[("A", "J")], float)
    assert isinstance(instance_font["A"].contours[0][0].x, float)


def test_interpolation_rounding(ufo_module, data_dir):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "MutatorSans" / "MutatorSans.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    designspace.instances[4].location = {"weight": 123.456, "width": 789.123}
    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace, round_geometry=True
    )

    instance_font = generator.generate_instance(designspace.instances[4])
    assert isinstance(instance_font.info.ascender, int)
    assert isinstance(instance_font.kerning[("A", "J")], int)
    assert isinstance(instance_font["A"].contours[0][0].x, int)


def test_weight_class_from_wght_axis():
    assert ufo2ft.instantiator.weight_class_from_wght_value(-500) == 1
    assert ufo2ft.instantiator.weight_class_from_wght_value(1.1) == 1
    assert ufo2ft.instantiator.weight_class_from_wght_value(1) == 1
    assert ufo2ft.instantiator.weight_class_from_wght_value(500.6) == 501
    assert ufo2ft.instantiator.weight_class_from_wght_value(1000) == 1000
    assert ufo2ft.instantiator.weight_class_from_wght_value(1000.0) == 1000
    assert ufo2ft.instantiator.weight_class_from_wght_value(1000.1) == 1000
    assert ufo2ft.instantiator.weight_class_from_wght_value(2000.1) == 1000


def test_width_class_from_wdth_axis():
    assert ufo2ft.instantiator.width_class_from_wdth_value(-500) == 1
    assert ufo2ft.instantiator.width_class_from_wdth_value(50) == 1
    assert ufo2ft.instantiator.width_class_from_wdth_value(62.5) == 2
    assert ufo2ft.instantiator.width_class_from_wdth_value(75) == 3
    assert ufo2ft.instantiator.width_class_from_wdth_value(87.5) == 4
    assert ufo2ft.instantiator.width_class_from_wdth_value(100) == 5
    assert ufo2ft.instantiator.width_class_from_wdth_value(112) == 6
    assert ufo2ft.instantiator.width_class_from_wdth_value(112.5) == 6
    assert ufo2ft.instantiator.width_class_from_wdth_value(125) == 7
    assert ufo2ft.instantiator.width_class_from_wdth_value(130) == 7
    assert ufo2ft.instantiator.width_class_from_wdth_value(150) == 8
    assert ufo2ft.instantiator.width_class_from_wdth_value(190) == 9
    assert ufo2ft.instantiator.width_class_from_wdth_value(200) == 9
    assert ufo2ft.instantiator.width_class_from_wdth_value(1000) == 9


def test_swap_glyph_names(ufo_module, data_dir):
    ufo = openFont(data_dir / "SwapGlyphNames" / "A.ufo", ufo_module=ufo_module)

    ufo2ft.instantiator.swap_glyph_names(ufo, "a", "a.swap")

    # Test swapped outlines.
    assert ufo["a"].unicode == 0x61
    assert len(ufo["a"]) == 1
    assert len(ufo["a"][0]) == 8
    assert ufo["a"].width == 666
    assert ufo["a.swap"].unicode is None
    assert len(ufo["a.swap"]) == 1
    assert len(ufo["a.swap"][0]) == 4
    assert ufo["a.swap"].width == 600

    # Test swapped components.
    assert sorted(c.baseGlyph for c in ufo["aaa"].components) == [
        "a.swap",
        "a.swap",
        "x",
    ]
    assert sorted(c.baseGlyph for c in ufo["aaa.swap"].components) == ["a", "a", "y"]

    # Test swapped anchors.
    assert [dict(a) for a in ufo["a"].anchors] == [
        dict(x=153, y=0, name="bottom"),
        dict(x=153, y=316, name="top"),
    ]
    assert [dict(a) for a in ufo["a.swap"].anchors] == [
        dict(x=351, y=0, name="bottom"),
        dict(x=351, y=613, name="top"),
    ]

    # Test swapped glyph kerning.
    assert ufo.kerning == {
        ("public.kern1.a", "x"): 10,
        ("public.kern1.aswap", "x"): 20,
        ("a", "y"): 40,
        ("a.swap", "y"): 30,
        ("y", "a"): 60,
        ("y", "a.swap"): 50,
    }

    # Test swapped group membership.
    assert ufo.groups == {
        "public.kern1.a": ["a.swap"],
        "public.kern1.aswap": ["a"],
        "public.kern2.a": ["a.swap", "a"],
    }

    # Swap a second time.
    ufo2ft.instantiator.swap_glyph_names(ufo, "aaa", "aaa.swap")

    # Test swapped glyphs.
    assert sorted(c.baseGlyph for c in ufo["aaa"].components) == ["a", "a", "y"]
    assert sorted(c.baseGlyph for c in ufo["aaa.swap"].components) == [
        "a.swap",
        "a.swap",
        "x",
    ]

    # Test for no leftover temporary glyphs.
    assert {g.name for g in ufo} == {
        "space",
        "a",
        "a.swap",
        "aaa",
        "aaa.swap",
        "x",
        "y",
    }

    with pytest.raises(ufo2ft.instantiator.InstantiatorError, match="Cannot swap"):
        ufo2ft.instantiator.swap_glyph_names(ufo, "aaa", "aaa.swapa")


def test_swap_glyph_names_spec(ufo_module, data_dir):
    """Test that the rule example in the designspaceLib spec works.

    `adieresis` should look the same as before the rule application.

    [1]: fonttools/Doc/source/designspaceLib#ufo-instances
    """
    ufo = openFont(data_dir / "SwapGlyphNames" / "B.ufo", ufo_module=ufo_module)
    ufo2ft.instantiator.swap_glyph_names(ufo, "a", "a.alt")

    assert sorted(c.baseGlyph for c in ufo["adieresis"].components) == [
        "a.alt",
        "dieresiscomb",
    ]
    assert sorted(c.baseGlyph for c in ufo["adieresis.alt"].components) == [
        "a",
        "dieresiscomb",
    ]


def test_rules_are_applied_deterministically(ufo_module, data_dir):
    """Test that a combination of designspace rules that end up mapping
    serveral input glyphs to the same destination glyph result in a correct and
    deterministic series of glyph swaps.

    The example is a font with 2 Q designs that depend on a style axis
        style < 0.5: Q        style >= 0.5: Q.ss01
    and each Q also has an alternative shape in bolder weights (like Skia)
        weight < 780: Q       weight >= 780: Q.alt
        weight < 730: Q.ss01  weight >= 730: Q.ss01.alt

    Then we generate an instance at style = 1, weight = 900. From the rules,
    the default CMAP entry for Q should have the outlines of Q.ss01.alt from
    the black UFO.
    """
    doc = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "DesignspaceRuleOrder" / "MyFont.designspace"
    )
    doc.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    generator = ufo2ft.instantiator.Instantiator.from_designspace(doc)
    instance = generator.generate_instance(doc.instances[0])
    pen = RecordingPen()
    instance["Q"].draw(pen)
    instance_recording = pen.value

    black_ufo = openFont(
        data_dir / "DesignspaceRuleOrder" / "MyFont_Black.ufo", ufo_module=ufo_module
    )
    pen = RecordingPen()
    black_ufo["Q.ss01.alt"].draw(pen)
    black_ufo_recording = pen.value

    assert instance_recording == black_ufo_recording


def test_raise_no_default_master(ufo_module, data_dir):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "MutatorSans" / "MutatorSans_no_default.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))

    with pytest.raises(ufo2ft.instantiator.InstantiatorError, match="no default"):
        ufo2ft.instantiator.Instantiator.from_designspace(
            designspace, round_geometry=True
        )


def test_raise_failed_glyph_interpolation(ufo_module, data_dir):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "DesignspaceBrokenTest" / "DesignspaceTest.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    generator = ufo2ft.instantiator.Instantiator.from_designspace(designspace)

    with pytest.raises(
        ufo2ft.instantiator.InstantiatorError, match="Failed to generate instance"
    ):
        for instance in designspace.instances:
            instance.font = generator.generate_instance(instance)


def test_ignore_failed_glyph_interpolation(ufo_module, data_dir):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "DesignspaceBrokenTest" / "DesignspaceTest.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    generator = ufo2ft.instantiator.Instantiator.from_designspace(designspace)
    generator.skip_export_glyphs.append("asas")

    for instance in designspace.instances:
        instance.font = generator.generate_instance(instance)
        assert (
            not instance.font["asas"].contours and not instance.font["asas"].components
        )


def test_raise_anisotropic_location(ufo_module, data_dir):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "MutatorSans" / "MutatorSans-width-only.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    designspace.instances[0].location["width"] = (100, 900)

    with pytest.raises(
        ufo2ft.instantiator.InstantiatorError, match="anisotropic instance locations"
    ):
        ufo2ft.instantiator.Instantiator.from_designspace(
            designspace, round_geometry=True
        )


def test_copy_nonkerning_group(ufo_module, data_dir):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "DesignspaceTest" / "DesignspaceTest.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    generator = ufo2ft.instantiator.Instantiator.from_designspace(designspace)

    instance_font = generator.generate_instance(designspace.instances[0])
    assert instance_font.groups == {
        "nonkerning_group": ["A"],
        "public.kern2.asdf": ["A"],
    }


def test_interpolation(ufo_module, data_dir):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "DesignspaceTest" / "DesignspaceTest.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace, round_geometry=True
    )

    instance_font = generator.generate_instance(designspace.instances[0])
    assert instance_font["l"].width == 220


def test_interpolation_only_default(ufo_module, data_dir, caplog):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "MutatorSans" / "MutatorSans.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    for name in designspace.default.font.glyphOrder:
        if name != "A":
            del designspace.default.font[name]

    with caplog.at_level(logging.WARNING):
        generator = ufo2ft.instantiator.Instantiator.from_designspace(
            designspace, round_geometry=True
        )
    assert "contains glyphs that are missing from the" in caplog.text

    instance_font = generator.generate_instance(designspace.instances[0])
    assert {g.name for g in instance_font} == {"A"}


def test_interpolation_masters_as_instances(ufo_module, data_dir):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir
        / "DesignspaceBrokenTest"
        / "Designspace-MastersAsInstances.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace, round_geometry=True
    )

    instance_font = generator.generate_instance(designspace.instances[0])
    assert instance_font.info.styleName == "Light ASDF"
    assert instance_font["l"].width == 160
    instance_font = generator.generate_instance(designspace.instances[1])
    assert instance_font.info.styleName == "Bold ASDF"
    assert instance_font["l"].width == 280


def test_non_default_layer(ufo_module, data_dir, caplog):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "MutatorSans" / "MutatorSans-non-default-layer.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace, round_geometry=True
    )
    instance_font = generator.generate_instance(designspace.instances[0])
    assert {g.name for g in instance_font} == {"A", "S", "W"}


def test_instance_attributes(ufo_module, data_dir):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "DesignspaceTest" / "DesignspaceTest-instance-attrs.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace, round_geometry=True
    )

    instance_font = generator.generate_instance(designspace.instances[0])
    assert instance_font.info.familyName == "aaa"
    assert instance_font.info.styleName == "sss"
    assert instance_font.info.postscriptFontName == "ppp"
    assert instance_font.info.styleMapFamilyName == "yyy"
    assert instance_font.info.styleMapStyleName == "xxx"


def test_instance_no_attributes(ufo_module, data_dir, caplog):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "DesignspaceTest" / "DesignspaceTest-bare.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace, round_geometry=True
    )

    with caplog.at_level(logging.WARNING):
        instance_font = generator.generate_instance(designspace.instances[0])
    assert "missing the stylename attribute" in caplog.text

    assert instance_font.info.familyName == "MyFont"
    assert instance_font.info.styleName == "Light"
    assert instance_font.info.postscriptFontName is None
    assert instance_font.info.styleMapFamilyName is None
    assert instance_font.info.styleMapStyleName is None


def test_instance_lib_attributes(ufo_module, data_dir, caplog):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "MutatorSans" / "MutatorSans.designspace"
    )
    designspace.instances[0].lib["public.fontInfo"] = {
        "openTypeOS2Panose": [
            2,
            11,
            5,
            4,
            2,
            2,
            2,
            2,
            2,
            4,
        ],
        "invalidFontInfoAttribute": "foobarbaz",
    }
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace, round_geometry=True
    )

    with caplog.at_level(logging.WARNING):
        instance_font = generator.generate_instance(designspace.instances[0])

    assert instance_font.info.openTypeOS2Panose == [2, 11, 5, 4, 2, 2, 2, 2, 2, 4]
    assert (
        "Font 'MutatorMathTest' at instance location {'width': 0.0, 'weight': 0.0} "
        "has an unknown font info attribute 'invalidFontInfoAttribute' "
        "with value foobarbaz. This will be ignored."
    ) in caplog.text

    instance_font2 = generator.generate_instance(designspace.instances[1])
    assert instance_font2.info.openTypeOS2Panose is None


def test_axis_mapping(ufo_module, data_dir):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "DesignspaceTest" / "DesignspaceTest-wght-wdth.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace, round_geometry=True
    )

    instance_font = generator.generate_instance(designspace.instances[0])
    assert instance_font.info.openTypeOS2WeightClass == 400
    assert instance_font.info.openTypeOS2WidthClass == 5
    assert instance_font.info.italicAngle is None
    assert instance_font.lib["designspace.location"] == [
        ("weight", 100.0),
        ("width", 100.0),
    ]


def test_axis_mapping_manual_os2_classes(ufo_module, data_dir):
    # The classes follow the instance location, not the masters' (interpolated)
    # values: the instance sits at weight 400 and, as the instance location leaves
    # out the width axis, at the default width 100.
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "DesignspaceTest" / "DesignspaceTest-wght-wdth.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    designspace.sources[0].font.info.openTypeOS2WeightClass = 800
    designspace.sources[0].font.info.openTypeOS2WidthClass = 7
    designspace.sources[1].font.info.openTypeOS2WeightClass = 900
    designspace.sources[1].font.info.openTypeOS2WidthClass = 9
    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace, round_geometry=True
    )

    instance_font = generator.generate_instance(designspace.instances[0])
    assert instance_font.info.openTypeOS2WeightClass == 400
    assert instance_font.info.openTypeOS2WidthClass == 5
    assert instance_font.info.italicAngle is None
    assert instance_font.lib["designspace.location"] == [
        ("weight", 100.0),
        ("width", 100.0),
    ]


def test_axis_mapping_no_os2_width_class_inference(ufo_module, data_dir):
    # Without a wdth axis the width class is not derived from the location, so
    # whatever the masters say (here interpolated) is kept. The weight class
    # still follows the location.
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "DesignspaceTest" / "DesignspaceTest-bare.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    designspace.sources[0].font.info.openTypeOS2WeightClass = 800
    designspace.sources[1].font.info.openTypeOS2WeightClass = 900
    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace, round_geometry=True
    )

    instance_font = generator.generate_instance(designspace.instances[0])
    assert instance_font.info.openTypeOS2WeightClass == 400
    assert instance_font.info.openTypeOS2WidthClass is None
    assert instance_font.info.italicAngle is None
    assert instance_font.lib["designspace.location"] == [("weight", 100.0)]

    designspace.sources[0].font.info.openTypeOS2WidthClass = 3
    designspace.sources[1].font.info.openTypeOS2WidthClass = 5
    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace, round_geometry=True
    )
    instance_font = generator.generate_instance(designspace.instances[0])
    assert instance_font.info.openTypeOS2WeightClass == 400
    assert instance_font.info.openTypeOS2WidthClass == 4


def test_os2_classes_from_location_in_static_source(ufo_module):
    # A designspace with a single source, the instance at its location: the
    # instance inherits the whole fontinfo from the source, but the weight and
    # width class still come from the (here wdth 1) instance location.
    d = designspaceLib.DesignSpaceDocument()
    d.addAxisDescriptor(name="Width", tag="wdth", minimum=1, default=1, maximum=200)
    d.addSourceDescriptor(location={"Width": 1}, font=ufo_module.Font())
    d.addInstanceDescriptor(styleName="Regular", location={"Width": 1})
    d.sources[0].font.info.openTypeOS2WeightClass = 400
    d.sources[0].font.info.openTypeOS2WidthClass = 5
    d.sources[0].font.info.openTypeOS2Type = []

    generator = ufo2ft.instantiator.Instantiator.from_designspace(d)

    instance_font = generator.generate_instance(d.instances[0])
    assert instance_font.info.openTypeOS2Type == []  # inherited from the source
    assert instance_font.info.openTypeOS2WeightClass == 400  # no wght axis: kept
    assert instance_font.info.openTypeOS2WidthClass == 1


@pytest.mark.parametrize(
    "axis_tag, axis_minimum, axis_maximum, user_value, expected",
    [
        ("wght", 0, 1200, 0, 1),
        ("wght", 0, 1200, 400.4, 400),
        ("wght", 0, 1200, 700.7, 701),
        ("wght", 0, 1200, 1200, 1000),
        ("wdth", 25, 300, 25, 1),
        ("wdth", 25, 300, 87.5, 4),
        ("wdth", 25, 300, 100, 5),
        ("wdth", 25, 300, 105, 5),
        ("wdth", 25, 300, 110, 6),
        ("wdth", 25, 300, 175, 9),
        ("wdth", 25, 300, 300, 9),
    ],
)
def test_os2_classes_from_location_rounded_and_clamped(
    ufo_module, axis_tag, axis_minimum, axis_maximum, user_value, expected
):
    d = designspaceLib.DesignSpaceDocument()
    d.addAxisDescriptor(
        name="Axis",
        tag=axis_tag,
        minimum=axis_minimum,
        default=axis_minimum,
        maximum=axis_maximum,
    )
    d.addSourceDescriptor(location={"Axis": axis_minimum}, font=ufo_module.Font())
    d.addSourceDescriptor(location={"Axis": axis_maximum}, font=ufo_module.Font())
    d.addInstanceDescriptor(styleName="Instance", location={"Axis": user_value})
    for source in d.sources:
        # Set on both masters, so any interpolation of them would give 123 and 7.
        source.font.info.openTypeOS2WeightClass = 123
        source.font.info.openTypeOS2WidthClass = 7

    generator = ufo2ft.instantiator.Instantiator.from_designspace(d)

    info = generator.generate_instance(d.instances[0]).info
    if axis_tag == "wght":
        assert info.openTypeOS2WeightClass == expected
        assert info.openTypeOS2WidthClass == 7
    else:
        assert info.openTypeOS2WeightClass == 123
        assert info.openTypeOS2WidthClass == expected


def test_os2_classes_instance_lib_public_fontinfo_wins(ufo_module, data_dir):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "DesignspaceTest" / "DesignspaceTest-wght-wdth.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    designspace.instances[0].lib["public.fontInfo"] = {
        "openTypeOS2WeightClass": 333,
        "openTypeOS2WidthClass": 2,
    }
    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace, round_geometry=True
    )

    instance_font = generator.generate_instance(designspace.instances[0])
    assert instance_font.info.openTypeOS2WeightClass == 333
    assert instance_font.info.openTypeOS2WidthClass == 2


def test_axis_mapping_no_os2_class_inference(ufo_module, data_dir):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "DesignspaceTest" / "DesignspaceTest-opsz.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace, round_geometry=True
    )

    instance_font = generator.generate_instance(designspace.instances[0])
    assert instance_font.info.openTypeOS2WeightClass is None
    assert instance_font.info.openTypeOS2WidthClass is None
    assert instance_font.info.italicAngle is None
    assert instance_font.lib["designspace.location"] == [("optical", 15.0)]


def test_axis_mapping_italicAngle_inference(ufo_module, data_dir):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "DesignspaceTest" / "DesignspaceTest-slnt.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace, round_geometry=True
    )

    instance_font = generator.generate_instance(designspace.instances[0])
    assert instance_font.info.openTypeOS2WeightClass is None
    assert instance_font.info.openTypeOS2WidthClass is None
    assert instance_font.info.italicAngle == 40.123
    assert instance_font.lib["designspace.location"] == [("slant", 40.123)]


def test_lib_into_instance(ufo_module, data_dir):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "DesignspaceTest" / "DesignspaceTest-lib.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace, round_geometry=True
    )

    assert designspace.default.font.lib["blorb"] == "asasa"
    assert "public.skipExportGlyphs" not in designspace.sources[0].font.lib

    instance_font = generator.generate_instance(designspace.instances[0])
    assert instance_font.lib["blorb"] == "asasa"
    assert instance_font.lib["public.skipExportGlyphs"] == ["a", "b", "c"]

    instance_font2 = generator.generate_instance(designspace.instances[1])
    assert instance_font2.lib["blorb"] == "asasa"
    assert instance_font2.lib["public.skipExportGlyphs"] == ["a", "b", "c"]


def test_font_info_fallback_in_instance(ufo_module, data_dir):
    """Test that font info attributes are correctly copied according to the designspace
    docs fallback rules [1]. Notes: language "de" is 0x0407/1031.

    [1]:https://fonttools.readthedocs.io/en/stable/designspaceLib/index.html#common-lib-key-registry
    """
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "DesignspaceTest" / "DesignspaceTest-name.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace, round_geometry=True
    )

    def assert_name_record_in_list(name_record, name_record_list):
        matched_name_records = [
            x
            for x in name_record_list
            if x["platformID"] == name_record["platformID"]
            and x["encodingID"] == name_record["encodingID"]
            and x["languageID"] == name_record["languageID"]
            and x["nameID"] == name_record["nameID"]
        ]
        # only one name record should match with given platformID,
        # encodingID, languageID, nameID
        assert len(matched_name_records) == 1
        # and the string value should match
        assert matched_name_records[0]["string"] == name_record["string"]

    # font info from the default source
    assert designspace.default.font.info.familyName == "MyFont"
    assert designspace.default.font.info.styleName == "Light"
    assert designspace.default.font.info.xHeight == 0
    assert designspace.default.font.info.openTypeNameRecords is None
    assert designspace.default.font.info.openTypeNameSampleText is None
    assert designspace.default.font.info.postscriptFontName == "MyFont-Light"
    # font info from the designspace root lib
    assert designspace.lib["public.fontInfo"]["familyName"] == "MyFont VF"
    assert designspace.lib["public.fontInfo"]["styleName"] == "Regular"
    assert designspace.lib["public.fontInfo"]["versionMajor"] == 1
    assert designspace.lib["public.fontInfo"]["versionMinor"] == 0
    assert designspace.lib["public.fontInfo"]["xHeight"] == 50
    assert "openTypeNameSampleText" not in designspace.lib["public.fontInfo"]
    assert_name_record_in_list(
        {
            "platformID": 3,
            "encodingID": 1,
            "languageID": 1031,
            "nameID": 0,
            "string": "Urheberrecht 2025",
        },
        designspace.lib["public.fontInfo"]["openTypeNameRecords"],
    )

    # instance 0 has no instance font info, should use root lib attributes
    assert designspace.instances[0].lib == {}
    assert designspace.instances[0].familyName is None
    assert designspace.instances[0].styleName is None
    instance_light_font = generator.generate_instance(designspace.instances[0])
    assert instance_light_font.info.familyName == "MyFont VF"
    assert instance_light_font.info.styleName == "Regular"
    assert instance_light_font.info.versionMajor == 1
    assert instance_light_font.info.versionMinor == 0
    assert instance_light_font.info.xHeight == 50
    assert instance_light_font.info.openTypeNameSampleText is None
    # although the default source defines a 'postscriptFontName', this is considered
    # instance-specific and does not be copied (unless when there's only one source
    # and can unambiguously be copied to all instances, as they'll all be at the
    # default location, see `test_static_font_default_instance_inherits_all_fontinfo`
    assert instance_light_font.info.postscriptFontName is None
    assert_name_record_in_list(
        {
            "platformID": 3,
            "encodingID": 1,
            "languageID": 1031,
            "nameID": 0,
            "string": "Urheberrecht 2025",
        },
        instance_light_font.info.openTypeNameRecords,
    )

    # instance 4 add new fontinfo attributes
    assert (
        designspace.instances[4].lib["public.fontInfo"]["openTypeNameSampleText"]
        == "Sample text for Bold instance"
    )
    assert designspace.instances[4].familyName == "MyFont"
    assert designspace.instances[4].styleName == "Bold"
    assert designspace.instances[4].localisedFamilyName == {"de": "MehrNamenTest"}
    assert designspace.instances[4].localisedStyleName == {}
    assert designspace.instances[4].localisedStyleMapFamilyName == {}
    assert designspace.instances[4].localisedStyleMapStyleName == {}
    assert {
        "platformID": 3,
        "encodingID": 1,
        "languageID": 1031,
        "nameID": 19,
        "string": "Beispieltext für die Fettschrift",
    } in designspace.instances[4].lib["public.fontInfo"]["openTypeNameRecords"]
    instance_bold_font = generator.generate_instance(designspace.instances[4])
    assert instance_bold_font.info.familyName == "MyFont"
    assert instance_bold_font.info.styleName == "Bold"
    assert (
        instance_bold_font.info.openTypeNameSampleText
        == "Sample text for Bold instance"
    )
    # check if lib-public.fontInfo-openTypeNameRecords is merged correctly
    assert_name_record_in_list(
        {
            "platformID": 3,
            "encodingID": 1,
            "languageID": 1031,
            "nameID": 0,
            "string": "Urheberrecht 2025",
        },
        instance_bold_font.info.openTypeNameRecords,
    )
    assert_name_record_in_list(
        {
            "platformID": 3,
            "encodingID": 1,
            "languageID": 1031,
            "nameID": 1,
            "string": "MehrNamenTest",
        },
        instance_bold_font.info.openTypeNameRecords,
    )
    assert_name_record_in_list(
        {
            "platformID": 3,
            "encodingID": 1,
            "languageID": 1031,
            "nameID": 16,
            "string": "MehrNamenTest",
        },
        instance_bold_font.info.openTypeNameRecords,
    )
    assert_name_record_in_list(
        {
            "platformID": 3,
            "encodingID": 1,
            "languageID": 1031,
            "nameID": 19,
            "string": "Beispieltext für die Fettschrift",
        },
        instance_bold_font.info.openTypeNameRecords,
    )

    # instance 1 has font info and multilingual familyName attributes,
    # but stylemapfamilyname not in, should autogenerate from familyName
    assert designspace.instances[1].familyName == "MyFont"
    assert designspace.instances[1].styleName == "SemiLight"
    assert designspace.instances[1].localisedFamilyName == {"de": "MehrNamenTest"}
    assert designspace.instances[1].localisedStyleName == {"de": "HalbLeicht"}
    assert designspace.instances[1].localisedStyleMapFamilyName == {}
    assert designspace.instances[1].localisedStyleMapStyleName == {}
    instance_semilight_font = generator.generate_instance(designspace.instances[1])
    assert instance_semilight_font.info.familyName == "MyFont"
    assert instance_semilight_font.info.styleName == "SemiLight"
    assert_name_record_in_list(
        {
            "platformID": 3,
            "encodingID": 1,
            "languageID": 0x0407,
            "nameID": 16,
            "string": "MehrNamenTest",
        },
        instance_semilight_font.info.openTypeNameRecords,
    )
    assert_name_record_in_list(
        {
            "platformID": 3,
            "encodingID": 1,
            "languageID": 0x0407,
            "nameID": 17,
            "string": "HalbLeicht",
        },
        instance_semilight_font.info.openTypeNameRecords,
    )
    assert_name_record_in_list(
        {
            "platformID": 3,
            "encodingID": 1,
            "languageID": 0x0407,
            "nameID": 1,
            "string": "MehrNamenTest HalbLeicht",
        },
        instance_semilight_font.info.openTypeNameRecords,
    )
    # check if lib-public.fontInfo-openTypeNameRecords is merged correctly
    assert_name_record_in_list(
        {
            "platformID": 3,
            "encodingID": 1,
            "languageID": 1031,
            "nameID": 0,
            "string": "Urheberrecht 2025",
        },
        instance_semilight_font.info.openTypeNameRecords,
    )

    # instance 2 has font info and all multilingual familyName attributes
    assert designspace.instances[2].localisedFamilyName == {"de": "MehrNamenTest"}
    assert designspace.instances[2].localisedStyleName == {"de": "DemiLeicht"}
    assert designspace.instances[2].localisedStyleMapFamilyName == {
        "de": "MehrNamenTest DemiLeichtx"
    }
    assert designspace.instances[2].localisedStyleMapStyleName == {"de": "Regular"}
    instance_demilight_font = generator.generate_instance(designspace.instances[2])
    assert len(instance_demilight_font.info.openTypeNameRecords) == 5
    assert_name_record_in_list(
        {
            "platformID": 3,
            "encodingID": 1,
            "languageID": 0x0407,
            "nameID": 16,
            "string": "MehrNamenTest",
        },
        instance_demilight_font.info.openTypeNameRecords,
    )
    assert_name_record_in_list(
        {
            "platformID": 3,
            "encodingID": 1,
            "languageID": 0x0407,
            "nameID": 17,
            "string": "DemiLeicht",
        },
        instance_demilight_font.info.openTypeNameRecords,
    )
    assert_name_record_in_list(
        {
            "platformID": 3,
            "encodingID": 1,
            "languageID": 0x0407,
            "nameID": 1,
            "string": "MehrNamenTest DemiLeichtx",
        },
        instance_demilight_font.info.openTypeNameRecords,
    )
    assert_name_record_in_list(
        {
            "platformID": 3,
            "encodingID": 1,
            "languageID": 0x0407,
            "nameID": 2,
            "string": "Regular",
        },
        instance_demilight_font.info.openTypeNameRecords,
    )
    # check if lib-public.fontInfo-openTypeNameRecords is merged correctly
    assert_name_record_in_list(
        {
            "platformID": 3,
            "encodingID": 1,
            "languageID": 1031,
            "nameID": 0,
            "string": "Urheberrecht 2025",
        },
        instance_demilight_font.info.openTypeNameRecords,
    )

    # instance 3 introduce fontinfo overrides
    assert designspace.instances[3].familyName == "MyFont"
    assert designspace.instances[3].styleName == "Regular"
    assert designspace.instances[3].lib["public.fontInfo"]["versionMajor"] == 3
    assert designspace.instances[3].lib["public.fontInfo"]["versionMinor"] == 141
    assert designspace.instances[3].lib["public.fontInfo"]["xHeight"] == 70
    assert designspace.instances[3].localisedFamilyName == {"de": "MehrNamenTest"}
    assert designspace.instances[3].localisedStyleName == {}
    assert designspace.instances[3].localisedStyleMapFamilyName == {}
    assert designspace.instances[3].localisedStyleMapStyleName == {}
    assert {
        "platformID": 3,
        "encodingID": 1,
        "languageID": 1031,
        "nameID": 0,
        "string": "Urheberrecht 2025 Overriden",
    } in designspace.instances[3].lib["public.fontInfo"]["openTypeNameRecords"]
    instance_regular_font = generator.generate_instance(designspace.instances[3])
    assert instance_regular_font.info.familyName == "MyFont"
    assert instance_regular_font.info.styleName == "Regular"
    assert instance_regular_font.info.versionMajor == 3
    assert instance_regular_font.info.versionMinor == 141
    assert instance_regular_font.info.xHeight == 70
    # check if lib-public.fontInfo-openTypeNameRecords is merged correctly
    # same platformID, encodingID, languageID, nameID should only exist once
    assert len(instance_regular_font.info.openTypeNameRecords) == 3
    assert_name_record_in_list(
        {
            "platformID": 3,
            "encodingID": 1,
            "languageID": 1031,
            "nameID": 0,
            "string": "Urheberrecht 2025 Overriden",
        },
        instance_regular_font.info.openTypeNameRecords,
    )
    assert_name_record_in_list(
        {
            "platformID": 3,
            "encodingID": 1,
            "languageID": 1031,
            "nameID": 1,
            "string": "MehrNamenTest",
        },
        instance_regular_font.info.openTypeNameRecords,
    )
    assert_name_record_in_list(
        {
            "platformID": 3,
            "encodingID": 1,
            "languageID": 1031,
            "nameID": 16,
            "string": "MehrNamenTest",
        },
        instance_regular_font.info.openTypeNameRecords,
    )


def test_font_info_fallback_should_skip_english_in_localized(ufo_module, data_dir):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "BagelFatOne-Regular.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))

    # fontmake calls `splitInterpolable` before constructing the Instantiator.
    # It does that to split a v5 designspace which may contain discrete axes into
    # 'interpolable' sub-designspaces. This code also handles generating instance
    # names from STAT-related elements like axis <labelname>. As part of this, it
    # can sometimes add "en" (English) names to the sub-doc instances' localized
    # names (English names are normally defined in the instance attributes, but
    # subsequent designspaceLib code wants to access all the instance names via
    # the same localized* interface).
    # The uf2ft code in Instantiator._generate_instance_info that handles
    # the localized instance names currently does not distinguish between the
    # true localized names and these "en" name duplicates, and ends up
    # writing unnecessary openTypeNameRecords for the latter.
    [(_, designspace2)] = designspaceLib.split.splitInterpolable(designspace)
    assert designspace.instances[0].localisedFamilyName == {}
    assert designspace2.instances[0].localisedFamilyName == {"en": "Bagel Fat One"}

    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace2, round_geometry=True
    )

    instance_font = generator.generate_instance(designspace2.instances[0])

    assert instance_font.info.familyName == "Bagel Fat One"
    assert instance_font.info.styleName == "Regular"
    assert instance_font.info.openTypeNameRecords is None


def test_data_independence(ufo_module, data_dir):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "DesignspaceTest" / "DesignspaceTest.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace, round_geometry=True
    )
    instance_font1 = generator.generate_instance(designspace.instances[0])
    designspace.instances[0].lib["aaaaaaaa"] = 1
    instance_font2 = generator.generate_instance(designspace.instances[0])

    instance_font1["l"].unicodes.append(2)
    assert instance_font1["l"].unicodes == [0x6C, 2]
    assert instance_font2["l"].unicodes == [0x6C]

    instance_font1["l"].lib["asdf"] = 1
    assert instance_font1["l"].lib == {"asdf": 1}
    assert not instance_font2["l"].lib

    generator.copy_lib["sdjkhsjdhjdf"] = 1
    instance_font1.lib["asdf"] = 1
    assert instance_font1.lib == {
        "asdf": 1,
        "blorb": "asasa",
        "designspace.location": [("weight", 100.0)],
        "public.skipExportGlyphs": [],
    }
    assert instance_font2.lib == {
        "blorb": "asasa",
        "designspace.location": [("weight", 100.0)],
        "public.skipExportGlyphs": [],
    }

    assert generator.copy_info.openTypeOS2Panose == [2, 11, 5, 4, 2, 2, 2, 2, 2, 4]
    generator.copy_info.openTypeOS2Panose.append(1000)
    assert instance_font1.info.openTypeOS2Panose == [2, 11, 5, 4, 2, 2, 2, 2, 2, 4]
    assert instance_font2.info.openTypeOS2Panose == [2, 11, 5, 4, 2, 2, 2, 2, 2, 4]

    # copy_feature_text not tested because it is a(n immutable) string

    assert not generator.skip_export_glyphs
    generator.skip_export_glyphs.extend(["a", "b"])
    assert not instance_font1.lib["public.skipExportGlyphs"]
    assert not instance_font2.lib["public.skipExportGlyphs"]
    instance_font1.lib["public.skipExportGlyphs"].append("z")
    assert not instance_font2.lib["public.skipExportGlyphs"]


def test_skipped_fontinfo_attributes():
    """Test that we consider all available font info attributes for copying."""
    import fontMath.mathInfo
    import fontTools.ufoLib

    SKIPPED_ATTRS = {
        "guidelines",
        "macintoshFONDFamilyID",
        "macintoshFONDName",
        "openTypeNameCompatibleFullName",
        "openTypeNamePreferredFamilyName",
        "openTypeNamePreferredSubfamilyName",
        "openTypeNameUniqueID",
        "openTypeNameWWSFamilyName",
        "openTypeNameWWSSubfamilyName",
        "postscriptFontName",
        "postscriptFullName",
        "postscriptUniqueID",
        "styleMapFamilyName",
        "styleMapStyleName",
        "styleName",
        "woffMetadataUniqueID",
        "year",
    }

    assert (
        fontTools.ufoLib.fontInfoAttributesVersion3
        - set(fontMath.mathInfo._infoAttrs.keys())
        - {"postscriptWeightName"}  # Handled in fontMath specially.
        - ufo2ft.instantiator.UFO_INFO_ATTRIBUTES_TO_COPY_TO_INSTANCES
        == SKIPPED_ATTRS
    )


def test_static_font_default_instance_inherits_all_fontinfo(data_dir, ufo_module):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "DesignspaceTest" / "DesignspaceTest-static.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))

    assert len(designspace.sources) == 1  # single-master, static font
    assert len(designspace.instances) == 1
    # the default source's fontinfo.plist has a `postscriptFontName`
    designspace.sources[0].font.info.postscriptFontName = "MyFont-Light"

    # the DS instance does not have a `postScriptFontName` attribute, nor
    # does it have a `public.fontInfo` dict
    assert designspace.instances[0].postScriptFontName is None
    assert "public.fontInfo" not in designspace.instances[0].lib

    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace, round_geometry=True
    )
    instance_font = generator.generate_instance(designspace.instances[0])

    # the instance inherits the postscriptFontName from the default source's
    # fontinfo.plist
    assert instance_font.info.postscriptFontName == "MyFont-Light"


def test_sparse_master_instance_at_non_default_location(ufo_module):
    """Designspaces with sparse/virtual masters (e.g. those Glyphs.app emits for a
    "Virtual Master" custom parameter) have only one source carrying fontinfo
    even though sources exist at non-default locations in design space. Instances
    at non-default locations must be generatable without tripping the
    is_static_font() assertion in _generate_instance_info.

    https://github.com/googlefonts/ufo2ft/issues/981
    """
    d = designspaceLib.DesignSpaceDocument()
    d.addAxisDescriptor(
        name="Pixel Shape", tag="PXSH", minimum=1, default=1, maximum=100
    )

    # Default source: carries fontinfo, default layer holds the glyph.
    default_font = ufo_module.Font()
    default_font.info.familyName = "Geist Pixel"
    default_font.info.styleName = "Regular"
    default_font.info.unitsPerEm = 1000
    default_font.info.ascender = 800
    default_font.info.descender = -200
    default_font.info.xHeight = 500
    default_font.info.capHeight = 700
    # instance-specific attribute that the multi-master path must NOT inherit
    default_font.info.postscriptFontName = "GeistPixel-Regular"
    default_glyph = default_font.newGlyph("A")
    default_glyph.width = 600
    pen = default_glyph.getPen()
    pen.moveTo((0, 0))
    pen.lineTo((600, 0))
    pen.lineTo((600, 700))
    pen.lineTo((0, 700))
    pen.closePath()

    # Sparse source: shares the same font object but points at a non-default
    # layer. collect_info_masters() will skip it because layerName is not None,
    # so info_mutator ends up with a single master.
    sparse_layer = default_font.newLayer("{100}")
    sparse_glyph = sparse_layer.newGlyph("A")
    sparse_glyph.width = 600
    pen = sparse_glyph.getPen()
    pen.moveTo((50, 50))
    pen.lineTo((550, 50))
    pen.lineTo((550, 650))
    pen.lineTo((50, 650))
    pen.closePath()

    d.addSourceDescriptor(
        name="Geist Pixel Regular",
        familyName="Geist Pixel",
        styleName="Regular",
        location={"Pixel Shape": 1},
        font=default_font,
    )
    d.addSourceDescriptor(
        name="Geist Pixel Regular {100}",
        familyName="Geist Pixel",
        styleName="Regular {100}",
        layerName="{100}",
        location={"Pixel Shape": 100},
        font=default_font,
    )
    d.addInstanceDescriptor(
        familyName="Geist Pixel",
        styleName="Circle",
        location={"Pixel Shape": 20},
    )

    generator = ufo2ft.instantiator.Instantiator.from_designspace(d)

    # info_mutator was built from only the default source (the sparse source was
    # skipped by collect_info_masters), so it reports as a single-master Variator.
    assert generator.info_mutator.is_static_font()

    # The bug: generating an instance at a non-default location currently trips
    # `assert all(v == 0.0 for v in location_normalized.values())`.
    instance_font = generator.generate_instance(d.instances[0])

    # Instance-specific attributes must NOT be inherited from the default source
    # when the instance is at a non-default location. (Only the static-font
    # path that runs at the default location is allowed to inherit them.)
    assert instance_font.info.postscriptFontName is None

    # The interpolating fontinfo (a no-op with a single info master) reduces to
    # the default master's values, which is what we want.
    assert instance_font.info.unitsPerEm == 1000
    assert instance_font.info.ascender == 800
    assert instance_font.info.descender == -200

    # Instance-level overrides still apply.
    assert instance_font.info.familyName == "Geist Pixel"
    assert instance_font.info.styleName == "Circle"


def test_designspace_v5_discrete_axis_raises_error(data_dir):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "MutatorSansLite" / "MutatorFamily_v5_discrete_axis.designspace"
    )
    # The error message should advise to use `splitInterpolable()`
    with pytest.raises(
        ufo2ft.instantiator.InstantiatorError, match="splitInterpolable"
    ):
        ufo2ft.instantiator.Instantiator.from_designspace(designspace)


def test_opentype_os2_panose_merging(ufo_module):
    """Test that openTypeOS2Panose values are properly merged across sources.

    Only panose values that are identical across all sources should be copied
    to instances. Different values should be set to 0.
    """
    d = designspaceLib.DesignSpaceDocument()
    d.addAxisDescriptor(
        name="Weight", tag="wght", minimum=300, default=300, maximum=900
    )

    font1 = ufo_module.Font()
    font1.info.openTypeOS2Panose = [2, 11, 5, 2, 4, 5, 4, 2, 2, 4]  # default source

    font2 = ufo_module.Font()
    font2.info.openTypeOS2Panose = [
        2,
        11,
        8,  # different at index 2
        2,
        4,
        5,
        4,
        2,
        2,
        4,
    ]

    font3 = ufo_module.Font()
    font3.info.openTypeOS2Panose = [
        2,
        11,
        5,
        3,  # different at index 3
        4,
        5,
        4,
        2,
        2,
        4,
    ]

    d.addSourceDescriptor(location={"Weight": 300}, font=font1)
    d.addSourceDescriptor(location={"Weight": 600}, font=font2)
    d.addSourceDescriptor(location={"Weight": 900}, font=font3)
    d.addInstanceDescriptor(styleName="Regular", location={"Weight": 400})
    d.addInstanceDescriptor(styleName="Bold", location={"Weight": 700})

    generator = ufo2ft.instantiator.Instantiator.from_designspace(d)

    instance1 = generator.generate_instance(d.instances[0])
    instance2 = generator.generate_instance(d.instances[1])

    # Indices 2 and 3 differ across sources, so they should be 0
    # All other indices are the same across sources
    expected_panose = [2, 11, 0, 0, 4, 5, 4, 2, 2, 4]

    assert instance1.info.openTypeOS2Panose == expected_panose
    assert instance2.info.openTypeOS2Panose == expected_panose


def test_opentype_os2_panose_all_different(ufo_module):
    """Test that when all panose values differ, the attribute is deleted."""
    d = designspaceLib.DesignSpaceDocument()
    d.addAxisDescriptor(
        name="Weight", tag="wght", minimum=300, default=300, maximum=900
    )

    # Create fonts with completely different panose values
    font1 = ufo_module.Font()
    font1.info.openTypeOS2Panose = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]

    font2 = ufo_module.Font()
    font2.info.openTypeOS2Panose = [10, 9, 8, 7, 6, 5, 4, 3, 2, 1]

    d.addSourceDescriptor(location={"Weight": 300}, font=font1)
    d.addSourceDescriptor(location={"Weight": 900}, font=font2)
    d.addInstanceDescriptor(styleName="Regular", location={"Weight": 600})

    generator = ufo2ft.instantiator.Instantiator.from_designspace(d)
    instance = generator.generate_instance(d.instances[0])

    # All values differ, so openTypeOS2Panose should be unset
    assert instance.info.openTypeOS2Panose is None


def test_opentype_os2_panose_missing_in_some_sources(ufo_module):
    """Test handling when some sources don't have panose values."""
    d = designspaceLib.DesignSpaceDocument()
    d.addAxisDescriptor(
        name="Weight", tag="wght", minimum=300, default=300, maximum=900
    )

    font1 = ufo_module.Font()
    font1.info.openTypeOS2Panose = [2, 11, 5, 2, 4, 5, 4, 2, 2, 4]

    # Second font doesn't have panose, doesn't contribute
    font2 = ufo_module.Font()
    assert font2.info.openTypeOS2Panose is None

    font3 = ufo_module.Font()
    font3.info.openTypeOS2Panose = [2, 11, 5, 2, 4, 5, 4, 2, 2, 4]

    d.addSourceDescriptor(location={"Weight": 300}, font=font1)
    d.addSourceDescriptor(location={"Weight": 600}, font=font2)
    d.addSourceDescriptor(location={"Weight": 900}, font=font3)
    d.addInstanceDescriptor(styleName="Regular", location={"Weight": 400})

    generator = ufo2ft.instantiator.Instantiator.from_designspace(d)
    instance = generator.generate_instance(d.instances[0])

    # The default source's panose should be copied since font2 has None and
    # font3 has same panose as font1
    assert instance.info.openTypeOS2Panose == [2, 11, 5, 2, 4, 5, 4, 2, 2, 4]


def test_opentype_os2_panose_single_source(ufo_module):
    """Test that panose values are preserved as-is when there's only one source.

    Cf. https://github.com/googlefonts/fontc/issues/1609
    """
    d = designspaceLib.DesignSpaceDocument()
    d.addAxisDescriptor(
        name="Weight", tag="wght", minimum=300, default=400, maximum=900
    )

    font1 = ufo_module.Font()
    font1.info.openTypeOS2Panose = [2, 11, 5, 2, 4, 5, 4, 2, 2, 4]

    d.addSourceDescriptor(location={"Weight": 400}, font=font1)
    d.addInstanceDescriptor(styleName="Regular", location={"Weight": 400})

    generator = ufo2ft.instantiator.Instantiator.from_designspace(d)

    instance = generator.generate_instance(d.instances[0])

    # With only one source, panose should be preserved as-is
    assert instance.info.openTypeOS2Panose == [2, 11, 5, 2, 4, 5, 4, 2, 2, 4]


def test_opentype_os2_panose_no_mutation_of_default(ufo_module):
    """Test that processing panose values doesn't mutate the default source."""
    d = designspaceLib.DesignSpaceDocument()
    d.addAxisDescriptor(
        name="Weight", tag="wght", minimum=300, default=300, maximum=900
    )

    font1 = ufo_module.Font()
    original_panose = [2, 11, 5, 2, 4, 5, 4, 2, 2, 4]
    font1.info.openTypeOS2Panose = original_panose.copy()

    font2 = ufo_module.Font()
    font2.info.openTypeOS2Panose = [
        2,
        11,
        8,  # different at index 2
        2,
        4,
        5,
        4,
        2,
        2,
        4,
    ]

    d.addSourceDescriptor(location={"Weight": 300}, font=font1)
    d.addSourceDescriptor(location={"Weight": 900}, font=font2)
    d.addInstanceDescriptor(styleName="Regular", location={"Weight": 600})

    generator = ufo2ft.instantiator.Instantiator.from_designspace(d)
    instance = generator.generate_instance(d.instances[0])

    # The instance should have merged panose with 0 at index 2
    assert instance.info.openTypeOS2Panose == [2, 11, 0, 2, 4, 5, 4, 2, 2, 4]

    # The default source should remain unchanged
    assert font1.info.openTypeOS2Panose == original_panose
    assert d.default.font.info.openTypeOS2Panose == original_panose


def test_opentype_os2_panose_instance_on_source(ufo_module):
    """Test that an instance sitting on a source takes that source's panose.

    Instances elsewhere get the panose values shared by all sources, and an
    instance's public.fontInfo still overrides the source's panose.
    """
    d = designspaceLib.DesignSpaceDocument()
    d.addAxisDescriptor(
        name="Weight", tag="wght", minimum=300, default=300, maximum=900
    )

    panoses = {
        300: [2, 11, 3, 3, 2, 2, 2, 2, 2, 4],  # default source
        600: [2, 11, 5, 3, 2, 2, 2, 2, 2, 4],
        900: [2, 11, 8, 4, 2, 2, 2, 2, 2, 4],
    }
    for weight, panose in panoses.items():
        font = ufo_module.Font()
        font.info.openTypeOS2Panose = panose
        d.addSourceDescriptor(location={"Weight": weight}, font=font)
    for weight in (300, 450, 600, 900):
        d.addInstanceDescriptor(styleName=f"W{weight}", location={"Weight": weight})
    override = [2, 11, 9, 4, 2, 2, 2, 2, 2, 4]
    d.addInstanceDescriptor(
        styleName="Override",
        location={"Weight": 900},
        lib={"public.fontInfo": {"openTypeOS2Panose": override}},
    )

    generator = ufo2ft.instantiator.Instantiator.from_designspace(d)
    panose = {
        instance.styleName: generator.generate_instance(instance).info.openTypeOS2Panose
        for instance in d.instances
    }

    assert panose == {
        "W300": panoses[300],
        "W450": [2, 11, 0, 0, 2, 2, 2, 2, 2, 4],
        "W600": panoses[600],
        "W900": panoses[900],
        "Override": override,
    }
    # The sources should remain unchanged
    for source in d.sources:
        assert source.font.info.openTypeOS2Panose == panoses[source.location["Weight"]]


def test_opentype_os2_panose_instance_on_source_without_panose(ufo_module):
    """Test that an instance on a source layer, or on a source with no panose of
    its own, gets the panose values shared by all sources."""
    d = designspaceLib.DesignSpaceDocument()
    d.addAxisDescriptor(
        name="Weight", tag="wght", minimum=300, default=300, maximum=900
    )

    default = ufo_module.Font()
    default.info.openTypeOS2Panose = [2, 11, 3, 3, 2, 2, 2, 2, 2, 4]
    bold = ufo_module.Font()
    bold.info.openTypeOS2Panose = [2, 11, 8, 4, 2, 2, 2, 2, 2, 4]
    bold.newLayer("support")
    no_panose = ufo_module.Font()

    d.addSourceDescriptor(location={"Weight": 300}, font=default)
    d.addSourceDescriptor(location={"Weight": 900}, font=bold)
    d.addSourceDescriptor(location={"Weight": 600}, font=bold, layerName="support")
    d.addSourceDescriptor(location={"Weight": 750}, font=no_panose)
    d.addInstanceDescriptor(styleName="Layer", location={"Weight": 600})
    d.addInstanceDescriptor(styleName="NoPanose", location={"Weight": 750})

    generator = ufo2ft.instantiator.Instantiator.from_designspace(d)

    for instance in d.instances:
        assert generator.generate_instance(instance).info.openTypeOS2Panose == [
            2,
            11,
            0,
            0,
            2,
            2,
            2,
            2,
            2,
            4,
        ]


@pytest.mark.parametrize(
    "panose_data,expected",
    [
        pytest.param(
            [[2, 11, 5], [2, 11, 8, 2, 4, 5, 4, 2, 2, 4, 99, 88, 77, 66, 55]],
            [2, 11, 0, 0, 0, 0, 0, 0, 0, 0],
            id="zero-padded",  # At least one source has length < 10 (will be padded)
        ),
        pytest.param(
            [
                [2, 11, 5, 2, 4, 5, 4, 2, 2, 4, 99, 88],
                [2, 11, 8, 2, 4, 5, 4, 2, 2, 4, 77, 66, 55],
            ],
            [2, 11, 0, 2, 4, 5, 4, 2, 2, 4],
            id="truncated",  # All sources have length > 10 (will be truncated)
        ),
    ],
)
def test_opentype_os2_panose_malformed_lengths(panose_data, expected, caplog):
    """Test handling of panose values with incorrect lengths (ufoLib2 only)."""
    ufo_module = pytest.importorskip("ufoLib2")

    d = designspaceLib.DesignSpaceDocument()
    d.addAxisDescriptor(
        name="Weight", tag="wght", minimum=300, default=300, maximum=900
    )

    fonts = []
    for i, panose_values in enumerate(panose_data):
        font = ufo_module.Font()
        font.info.openTypeOS2Panose = panose_values
        fonts.append(font)
        d.addSourceDescriptor(location={"Weight": 300 + i * 600}, font=font)

    d.addInstanceDescriptor(styleName="Regular", location={"Weight": 600})

    with caplog.at_level(logging.WARNING):
        generator = ufo2ft.instantiator.Instantiator.from_designspace(d)
        instance = generator.generate_instance(d.instances[0])

    # Should log a warning about invalid length
    assert (
        "openTypeOS2Panose values in designspace sources have invalid length"
        in caplog.text
    )

    # Should produce a valid result with exactly 10 values
    assert instance.info.openTypeOS2Panose == expected
    assert len(instance.info.openTypeOS2Panose) == 10


def test_strict_math_glyph(ufo_module, data_dir):
    designspace = designspaceLib.DesignSpaceDocument.fromfile(
        data_dir / "InstantiatorStrictMathGlyph" / "StrictMathGlyph.designspace"
    )
    designspace.loadSourceFonts(openFontFactory(ufo_module=ufo_module))
    generator = ufo2ft.instantiator.Instantiator.from_designspace(
        designspace, round_geometry=True
    )
    fonts = [
        generator.generate_instance(instance) for instance in designspace.instances
    ]
    assert len(fonts) == 1
    glyph = fonts[0]["test"]
    assert len(glyph.contours) == 1
    assert len(glyph.contours[0].points) == 16


def test_opentype_categories_from_source_at_instance_location(ufo_module):
    d = designspaceLib.DesignSpaceDocument()
    d.addAxisDescriptor(
        name="Weight", tag="wght", minimum=300, default=300, maximum=900
    )
    for weight, categories in [
        (300, {"a": "base"}),
        (600, None),
        (900, {"a": "base", "b": "base"}),
    ]:
        font = ufo_module.Font()
        font.newGlyph("a")
        font.newGlyph("b")
        if categories is not None:
            font.lib["public.openTypeCategories"] = categories
        d.addSourceDescriptor(location={"Weight": weight}, font=font)
    for weight in (300, 450, 600, 900):
        d.addInstanceDescriptor(styleName=str(weight), location={"Weight": weight})

    generator = ufo2ft.instantiator.Instantiator.from_designspace(d)
    categories = [
        generator.generate_instance(instance).lib["public.openTypeCategories"]
        for instance in d.instances
    ]

    # Only an instance on a source that defines categories takes them, the
    # others get the default source's.
    assert categories == [
        {"a": "base"},
        {"a": "base"},
        {"a": "base"},
        {"a": "base", "b": "base"},
    ]


@pytest.mark.parametrize("marked,empty", [(True, True), (False, True), (True, False)])
def test_explicit_empty_not_sparse_glyph(ufo_module, marked, empty):
    d = designspaceLib.DesignSpaceDocument()
    d.addAxisDescriptor(
        name="Weight", tag="wght", minimum=100, default=100, maximum=200
    )
    for value in (100, 200):
        font = ufo_module.Font()
        glyph = font.newGlyph("a")
        glyph.width = 500 if value == 100 else 700
        if value == 100 or not empty:
            pen = glyph.getPen()
            pen.moveTo((0, 0))
            pen.lineTo((100, 0))
            pen.lineTo((100, 100))
            pen.closePath()
        if value == 200 and marked:
            glyph.lib["com.github.googlei18n.ufo2ft.instantiator.emptyNotSparse"] = True
        d.addSourceDescriptor(location={"Weight": value}, font=font)
    d.addInstanceDescriptor(styleName="Bold", location={"Weight": 200})
    d.addInstanceDescriptor(styleName="Between", location={"Weight": 150})
    generator = ufo2ft.instantiator.Instantiator.from_designspace(d)
    glyph = generator.generate_instance(d.instances[0])["a"]
    if marked and empty:
        assert len(glyph) == 0
        assert glyph.width == 700
        with pytest.raises(ufo2ft.instantiator.InstantiatorError):
            generator.generate_instance(d.instances[1])
    else:
        assert len(glyph) == 1
        assert len(generator.generate_instance(d.instances[1])["a"]) == 1


@pytest.mark.parametrize(
    "start_deg,end_deg,expected_mid_deg",
    [
        (0, 90, 45),
        (0, 180, 90),
        (170, -170, 180),
        # the default master is the one with negative scales when decomposed
        (100, 80, 90),
        (180, 90, 135),
        # both ways round are equally short
        (180, 0, 270),
    ],
)
@pytest.mark.parametrize("scale", [(1, 1), (-1, 1), (1, -1)])
def test_component_rotation_interpolation(
    ufo_module, start_deg, end_deg, expected_mid_deg, scale
):
    from fontTools.misc.transform import Transform

    d = designspaceLib.DesignSpaceDocument()
    d.addAxisDescriptor(name="Rotation", tag="ROTA", minimum=0, default=0, maximum=100)
    t_start = tuple(Transform().rotate(math.radians(start_deg)).scale(*scale))
    t_end = tuple(Transform().rotate(math.radians(end_deg)).scale(*scale))
    for value, t in ((0, t_start), (100, t_end)):
        font = ufo_module.Font()
        base = font.newGlyph("base")
        pen = base.getPen()
        pen.moveTo((0, 0))
        pen.lineTo((100, 0))
        pen.lineTo((100, 100))
        pen.closePath()
        comp_glyph = font.newGlyph("comp")
        comp_glyph.getPen().addComponent("base", t)
        d.addSourceDescriptor(location={"Rotation": value}, font=font)

    d.addInstanceDescriptor(styleName="Start", location={"Rotation": 0})
    d.addInstanceDescriptor(styleName="Mid", location={"Rotation": 50})
    d.addInstanceDescriptor(styleName="End", location={"Rotation": 100})

    generator = ufo2ft.instantiator.Instantiator.from_designspace(d)
    start = generator.generate_instance(d.instances[0])["comp"].components[0]
    mid = generator.generate_instance(d.instances[1])["comp"].components[0]
    end = generator.generate_instance(d.instances[2])["comp"].components[0]

    assert start.transformation == pytest.approx(t_start, abs=1e-6)
    assert end.transformation == pytest.approx(t_end, abs=1e-6)

    expected = tuple(Transform().rotate(math.radians(expected_mid_deg)).scale(*scale))
    assert mid.transformation == pytest.approx(expected, abs=1e-6)


def test_component_combined_transform_interpolation(ufo_module):
    from fontTools.misc.transform import DecomposedTransform

    d = designspaceLib.DesignSpaceDocument()
    d.addAxisDescriptor(name="Weight", tag="wght", minimum=0, default=0, maximum=100)
    d0 = DecomposedTransform(
        translateX=10, translateY=20, rotation=0, scaleX=1, scaleY=1
    )
    d1 = DecomposedTransform(
        translateX=30, translateY=60, rotation=90, scaleX=2, scaleY=1.5
    )
    for value, dec in ((0, d0), (100, d1)):
        font = ufo_module.Font()
        base = font.newGlyph("base")
        pen = base.getPen()
        pen.moveTo((0, 0))
        pen.lineTo((100, 0))
        pen.lineTo((100, 100))
        pen.closePath()
        comp_glyph = font.newGlyph("comp")
        comp_glyph.getPen().addComponent("base", tuple(dec.toTransform()))
        d.addSourceDescriptor(location={"Weight": value}, font=font)

    d.addInstanceDescriptor(styleName="Mid", location={"Weight": 50})
    generator = ufo2ft.instantiator.Instantiator.from_designspace(d)
    mid = generator.generate_instance(d.instances[0])["comp"].components[0]

    expected = tuple(
        DecomposedTransform(
            translateX=20, translateY=40, rotation=45, scaleX=1.5, scaleY=1.25
        ).toTransform()
    )
    assert mid.transformation == pytest.approx(expected, abs=1e-6)
