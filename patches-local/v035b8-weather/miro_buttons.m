/*
 * libannibale-miro-buttons.dylib (SpringBoard only):
 * Remap iOS 26 physical hardware button bezel geometry and Elastic Volume HUD
 * to REDMI K80 Pro (miro) physical button positions (all on the RIGHT edge).
 *
 * K80 Pro physical layout measured on device (portrait, normalized 0..1 from top):
 *   Volume Up   : right edge (x = 1.0), y = 0.220 .. 0.288 (h = 0.068)
 *   Volume Down : right edge (x = 1.0), y = 0.290 .. 0.358 (h = 0.068)
 *   Volume Pair : right edge (x = 1.0), y = 0.220 .. 0.358 (center = 0.289)
 *   Power / Lock: right edge (x = 1.0), y = 0.408 .. 0.488 (h = 0.080)
 */
#import <UIKit/UIKit.h>
#include <objc/runtime.h>
#include <stdio.h>

#define K80_VOL_UP_Y      0.220
#define K80_VOL_UP_H      0.068
#define K80_VOL_DN_Y      0.290
#define K80_VOL_DN_H      0.068
#define K80_VOL_PAIR_Y    0.220
#define K80_VOL_PAIR_H    0.138
#define K80_VOL_CENTER_Y  0.289
#define K80_PWR_Y         0.408
#define K80_PWR_H         0.080

typedef CGRect (*norm_rect_fn)(id, SEL, NSInteger);
typedef CGPoint (*center_for_state_fn)(id, SEL, NSInteger, CGSize, CGRect);

static norm_rect_fn orig_norm_rect = NULL;
static center_for_state_fn orig_center_for_state = NULL;
static Class cls_elastic_vol = Nil;

static CGRect
miro_normalizedButtonHWRectForButton(id self, SEL _cmd, NSInteger button)
{
    switch (button) {
    case 0:
    case 2: /* Lock / Side button */
        return CGRectMake(1.0, K80_PWR_Y, 0.0, K80_PWR_H);
    case 3: /* Volume Up */
        return CGRectMake(1.0, K80_VOL_UP_Y, 0.0, K80_VOL_UP_H);
    case 4: /* Volume Down */
        return CGRectMake(1.0, K80_VOL_DN_Y, 0.0, K80_VOL_DN_H);
    case 10: /* Volume Combined (Up + Down) */
        return CGRectMake(1.0, K80_VOL_PAIR_Y, 0.0, K80_VOL_PAIR_H);
    default:
        return orig_norm_rect ? orig_norm_rect(self, _cmd, button) : CGRectZero;
    }
}

static CGPoint
miro_centerForState(id self, SEL _cmd, NSInteger state, CGSize sliderSize, CGRect bounds)
{
    CGPoint c = orig_center_for_state(self, _cmd, state, sliderSize, bounds);
    if (cls_elastic_vol && [self isKindOfClass:cls_elastic_vol] &&
        bounds.size.height > bounds.size.width) {
        c.x = bounds.size.width - c.x;
        c.y = bounds.size.height * K80_VOL_CENTER_Y;
    }
    return c;
}

__attribute__((constructor))
static void
miro_buttons_init(void)
{
    Class geomCls = objc_getClass("SBButtonBezelGeometryInfo");
    if (geomCls) {
        Method m = class_getInstanceMethod(geomCls, @selector(normalizedButtonHWRectForButton:));
        if (m) {
            orig_norm_rect = (norm_rect_fn)method_setImplementation(m, (IMP)miro_normalizedButtonHWRectForButton);
            fprintf(stderr, "annibale: miro-buttons: hooked SBButtonBezelGeometryInfo\n");
        }
    }

    cls_elastic_vol = objc_getClass("SBElasticVolumeViewController");
    Class valCls = objc_getClass("SBElasticValueViewController");
    if (valCls && cls_elastic_vol) {
        Method m = class_getInstanceMethod(valCls, @selector(centerForState:sliderSize:bounds:));
        if (m) {
            orig_center_for_state = (center_for_state_fn)method_setImplementation(m, (IMP)miro_centerForState);
            fprintf(stderr, "annibale: miro-buttons: hooked SBElasticValueViewController centerForState\n");
        }
    }
}
