// Plain words for NASA's dataset titles, by what the title says it measures. The first match is used.
// A title that matches nothing keeps its official name.
const MEANING: [RegExp, string][] = [
  [/vegetation ind/i, "How green the plants are"],
  [/leaf area index/i, "How much leaf cover there is"],
  [/vegetation continuous|tree cover/i, "Tree cover"],
  [/land cover dynamics/i, "When plants start and stop growing"],
  [/land cover type/i, "Type of land: forest, farm, city or water"],
  [/burned area/i, "Land burned by fires"],
  [/thermal anomalies|\bfire/i, "Active fires"],
  [/salinity/i, "Salt in the sea"],
  [/sea surface height|sea level|altimet/i, "Height of the sea"],
  [/sea surface temperature/i, "Sea temperature"],
  [/land surface temperature/i, "Temperature of the ground"],
  [/evapotranspiration/i, "Water going from land into the air"],
  [/(gross|net) primary produc/i, "Carbon taken in by plants"],
  [/surface reflectance/i, "Sunlight reflected by the ground"],
  [/albedo|brdf/i, "How much sunlight the land reflects"],
  [/soil moisture/i, "Moisture in the soil"],
  [/rainfall|precipitation/i, "Rain and snowfall"],
  [/precipitable water|water vapor \(h2o\)/i, "Water vapour in the air"],
  [/aerosol cloud/i, "Dust, haze, clouds and ozone"],
  [/aerosol/i, "Dust, smoke and haze in the air"],
  [/nitrogen dioxide|\bno2\b/i, "Nitrogen dioxide, an air pollutant"],
  [/sulfur dioxide|\bso2\b/i, "Sulphur dioxide, an air pollutant"],
  [/ozone/i, "Ozone in the air"],
  [/\bxco2\b|carbon dioxide/i, "Carbon dioxide in the air"],
  [/sea ice concentration/i, "How much of the sea is ice"],
  [/sea ice motion/i, "How sea ice moves"],
  [/sea ice age/i, "Age of sea ice"],
  [/sea ice/i, "Sea ice"],
  [/ice (sheet )?(surface )?velocit/i, "How fast the ice sheet moves"],
  [/ice thickness/i, "Thickness of the ice"],
  [/bedmachine|land ice height|ice sheet/i, "Shape and state of the ice sheet"],
  [/basal thermal/i, "Whether the bottom of the ice sheet is frozen"],
  [/snow cover/i, "Snow cover"],
  [/elevation|\bdem\b|topography/i, "Height of the land"],
  [/population density/i, "People per square kilometre"],
  [/population/i, "Where people live"],
  [/roads/i, "Roads"],
  [/ocean color|chlorophyll/i, "Colour of the sea, which shows tiny plants"],
  [/merged ir\b/i, "Heat seen from above, used to follow clouds"],
  [/air quality|carbon monoxide/i, "Carbon monoxide and air quality"],
  [/\bclouds?\b/i, "Clouds"],
];
const OFTEN: [RegExp, string][] = [
  [/16-day/i, "every 16 days"], [/8-day/i, "every 8 days"], [/4-day/i, "every 4 days"], [/hourly|\b3 hour/i, "through the day"],
  [/daily|\b1 day/i, "every day"], [/weekly/i, "every week"], [/monthly|\b1 month/i, "every month"], [/yearly|annual/i, "every year"],
];
const first = (list: [RegExp, string][], title: string) => list.find(([test]) => test.test(title))?.[1];

export function plain(title: string) {
  const what = first(MEANING, title);
  const often = first(OFTEN, title);
  return what ? (often ? `${what}, ${often}` : what) : title;
}
