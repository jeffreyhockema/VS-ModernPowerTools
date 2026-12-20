using System;
using Vintagestory.API.Client;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;

namespace OutdoorPower
{
    /// <summary>Fuel, chain / line / blade and grass bag of the tool in hand, as small bars above the hotbar.</summary>
    public class HudGauges : HudElement
    {
        string layout;

        public HudGauges(ICoreClientAPI capi) : base(capi) { }

        static readonly double[] fuelColor = { 0.80, 0.55, 0.20, 1 }, wearColor = { 0.55, 0.62, 0.68, 1 }, bagColor = { 0.42, 0.62, 0.28, 1 };

        /// <summary>Shares 0..1; a negative share hides that bar.</summary>
        public void Show(float fuel, float wear, float bag, string model)
        {
            string want = model + (fuel >= 0) + (bag >= 0);
            if (want != layout) Compose(want, fuel >= 0, bag >= 0, model);
            if (!IsOpened()) TryOpen();
            if (fuel >= 0) Set("fuel", fuel, 0.15f);
            Set("wear", wear, 0.1f);
            if (bag >= 0) Set("bag", bag, -1);
        }

        void Set(string key, float share, float low)
        {
            GuiElementStatbar bar = SingleComposer.GetStatbar(key);
            bar.SetValues(GameMath.Clamp(share, 0, 1) * 100, 0, 100);
            bar.ShouldFlash = share < low;
        }

        void Compose(string want, bool fuel, bool bag, string model)
        {
            layout = want;
            int rows = 1 + (fuel ? 1 : 0) + (bag ? 1 : 0);
            ElementBounds area = ElementBounds.Fixed(EnumDialogArea.CenterBottom, -285, -118, 250, rows * 17);
            CairoFont font = CairoFont.WhiteSmallText().WithFontSize(13).WithOrientation(EnumTextOrientation.Right).WithStroke(new double[] { 0, 0, 0, 0.6 }, 2);
            GuiComposer c = capi.Gui.CreateCompo("outdoorpower-gauges", area);
            int y = 0;
            void Row(string key, string label, double[] color)
            {
                c.AddStaticText(Lang.Get(label), font, ElementBounds.Fixed(0, y - 2, 96, 17));
                c.AddStatbar(ElementBounds.Fixed(104, y + 3, 140, 8), color, key);
                y += 17;
            }
            if (fuel) Row("fuel", "outdoorpower:gauge-fuel", fuelColor);
            Row("wear", "outdoorpower:gauge-wear-" + model, wearColor);
            if (bag) Row("bag", "outdoorpower:gauge-bag", bagColor);
            SingleComposer = c.Compose();
            foreach (string key in new[] { "fuel", "wear", "bag" }) SingleComposer.GetStatbar(key)?.SetLineInterval(25);
        }

        public void Hide()
        {
            if (IsOpened()) TryClose();
        }

        public override bool Focusable => false;
        public override bool ShouldReceiveKeyboardEvents() => false;
        public override bool ShouldReceiveMouseEvents() => false;
        public override EnumDialogType DialogType => EnumDialogType.HUD;
    }
}
