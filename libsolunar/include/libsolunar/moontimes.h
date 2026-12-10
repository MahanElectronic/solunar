/*============================================================================
  
  libsolunar 
  
  moontimes.h

  Copyright (c)1990-2020 Kevin Boone. Distributed under the terms of the
  GNU Public Licence, v3.0

  Modified 2026-12 by Mahan Electronic (MahanElectronic/solunar):
  moontimes_get_transits().

  ==========================================================================*/
#pragma once

#include <klib/klib.h>


BEGIN_DECLS

/* Determine moonrises in the specified time period, at the specific
 * location. The results are written into an array of time_t values
 * of size max. The number of moonrises, if any, is written to count.
 *
 * The are between 0 and 2 moonrises in any 24-hour period. This function
 * can work over longer periods, but bear in mind that it is iteractive,
 * and computationally expensive. */ 
extern void moontimes_get_moonrises (time_t start, time_t end, 
        double latitude, double longitude, time_t *rises, 
        int max, int *count);

/* See get_moonrises */
extern void moontimes_get_moonsets (time_t start, time_t end, 
        double latitude, double longitude, time_t *rises, 
        int max, int *count);

/* Determine the moon's upper transits (on the meridian, at its highest)
 * and lower transits (at its lowest) between start and end, seen from the
 * specified longitude, to the second. Up to max_upper and max_lower of
 * each are written; their numbers go to n_upper and n_lower. There is at
 * most one of each in an ordinary day (the moon comes back to the meridian
 * about every 24 hours 50 minutes). MahanElectronic fork. */
extern void moontimes_get_transits (time_t start, time_t end,
        double longitude, time_t *upper, int max_upper, int *n_upper,
        time_t *lower, int max_lower, int *n_lower);

END_DECLS
