/*============================================================================
  
  libsolunar 
  
  moontimes.h 

  Copyright (c)1990-2020 Kevin Boone. Distributed under the terms of the
  GNU Public Licence, v3.0

  Modified 2026-12 by Mahan Electronic (MahanElectronic/solunar):
  moontimes_get_transits(): upper and lower transits.

  ==========================================================================*/

#include <stdlib.h>
#include <stdio.h>
#include <memory.h>
#include <assert.h>
#include <math.h>
#include <libsolunar/moonephemera.h>
#include <libsolunar/moontimes.h>
#include <libsolunar/astroutil.h>
#include <klib/klog.h>

//static const double DEG_PER_HOUR = 360.0 / 24.0;
//static const double TWO_PI = 2.0 * M_PI; 

#define KLOG_CLASS "libsolunar.moontimes"

#define INTERVAL (15*60)

/*============================================================================
  
  moontimes_get_moonrises

  ==========================================================================*/
void moontimes_get_moonrises (time_t start, time_t end, double latitude, 
      double longitude, time_t *rises, int max, int *count) 
  {
  KLOG_IN
  assert (end > start);
  int diff = end - start;
  int npoints = diff / INTERVAL + 1;
  *count = 0;

  double *x = (double *) malloc (npoints * sizeof (double));
  double *y = (double *) malloc (npoints * sizeof (double));
  double *d_events = malloc (max * sizeof (double));

  time_t tx = start;
  for (int i = 0; i < npoints; i++)
    {
    double alt = moonephemera_get_sin_altitude
      (latitude, longitude, tx);
    x[i] = i * INTERVAL;
    y[i] = alt;
    tx += INTERVAL;
    }

  mathutil_get_positive_axis_crossings (x, y, npoints, d_events,
    max, count);
  // Axis crossing times are in seconds after the first x value, that
  //  is, seconds after the 'start' value

  for (int i = 0; i < *count; i++)
    rises[i] = start + d_events[i];

  free (d_events);
  free (x);
  free (y);

  KLOG_OUT
  }

/*============================================================================
  
  moontimes_get_moonsets

  ==========================================================================*/
void moontimes_get_moonsets (time_t start, time_t end, double latitude, 
      double longitude, time_t *rises, int max, int *count) 
  {
  KLOG_IN
  assert (end > start);
  int diff = end - start;
  int npoints = diff / INTERVAL + 1;
  *count = 0;

  double *x = (double *) malloc (npoints * sizeof (double));
  double *y = (double *) malloc (npoints * sizeof (double));
  double *d_events = malloc (max * sizeof (double));

  time_t tx = start;
  for (int i = 0; i < npoints; i++)
    {
    double alt = moonephemera_get_sin_altitude
      (latitude, longitude, tx);
    x[i] = i * INTERVAL;
    y[i] = alt;
    tx += INTERVAL;
    }

  mathutil_get_negative_axis_crossings (x, y, npoints, d_events,
    max, count);
  // Axis crossing times are in seconds after the first x value, that
  //  is, seconds after the 'start' value

  for (int i = 0; i < *count; i++)
    rises[i] = start + d_events[i];

  free (d_events);
  free (x);
  free (y);

  KLOG_OUT
  }

/*============================================================================
  
  moontimes_sin_hour_angle

  MahanElectronic fork. The sine of the moon's (geocentric) hour angle at
  time t, seen from longitude: it rises through 0 at the upper transit (the
  moon on the meridian, at its highest) and falls through 0 at the lower
  transit (at its lowest). The hour angle only grows, by about 14.5 degrees
  an hour.

  ==========================================================================*/
static double moontimes_sin_hour_angle (double longitude, time_t t)
  {
  double ra, dec;
  moonephemera_get_ra_and_dec (t, &ra, &dec);
  return mathutil_sin_deg (15.0 * (astroutil_lmst (t, longitude) - ra));
  }

/*============================================================================
  
  moontimes_get_transits

  MahanElectronic fork. Samples every INTERVAL from one interval before
  start to one after end, so that an event near either end is bracketed too
  (moontimes_get_moonrises cannot see one in its first interval), and narrows
  each sign change to a second by bisection.

  ==========================================================================*/
void moontimes_get_transits (time_t start, time_t end, double longitude,
      time_t *upper, int max_upper, int *n_upper,
      time_t *lower, int max_lower, int *n_lower)
  {
  KLOG_IN
  assert (end > start);
  *n_upper = 0;
  *n_lower = 0;

  time_t t0 = start - INTERVAL;
  double y0 = moontimes_sin_hour_angle (longitude, t0);
  while (t0 < end)
    {
    time_t t1 = t0 + INTERVAL;
    double y1 = moontimes_sin_hour_angle (longitude, t1);
    if ((y0 < 0) != (y1 < 0))
      {
      time_t lo = t0, hi = t1;
      while (hi - lo > 1)
        {
        time_t mid = lo + (hi - lo) / 2;
        if ((moontimes_sin_hour_angle (longitude, mid) < 0) == (y0 < 0))
          lo = mid;
        else
          hi = mid;
        }
      // hi is the first second on the other side
      if (hi >= start && hi <= end)
        {
        if (y0 < 0)
          {
          if (*n_upper < max_upper) upper[(*n_upper)++] = hi;
          }
        else
          {
          if (*n_lower < max_lower) lower[(*n_lower)++] = hi;
          }
        }
      }
    t0 = t1;
    y0 = y1;
    }

  KLOG_OUT
  }
