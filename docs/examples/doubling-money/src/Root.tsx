import { Composition } from 'remotion'
import { Short, TOTAL_FRAMES } from './Short'
import { CharacterSheet } from './CharacterSheet'
import { StreetStall } from './sets/StreetStall'
import { WarungBuSri } from './sets/WarungBuSri'
import { Pasar } from './sets/Pasar'
import { Restaurant } from './sets/Restaurant'
import { FoodEmpire } from './sets/FoodEmpire'

// 9:16 vertical, 30 fps.
const sets = { StreetStall, WarungBuSri, Pasar, Restaurant, FoodEmpire }
export const Root = () => (
  <>
    <Composition id="Short" component={Short} width={1080} height={1920} fps={30} durationInFrames={TOTAL_FRAMES} />
    {['dimas', 'busri', 'joko'].map((w) => (
      <Composition key={w} id={`Sheet-${w}`} component={CharacterSheet} defaultProps={{ who: w }} width={1920} height={1200} fps={30} durationInFrames={1} />
    ))}
    {Object.entries(sets).map(([id, C]) => (
      <Composition key={id} id={`Set-${id}`} component={C} width={1080} height={1920} fps={30} durationInFrames={30} />
    ))}
  </>
)
