import { useStore } from '@/store'
import { Choice, Sheet, Slider, Toggle } from './parts'
import { KEYS } from './keys'
const H = ({ children }: { children: string }) => <h3 className="mt-8 mb-2 border-b border-white/15 pb-1.5 text-[17px] font-semibold text-lamp first:mt-0">{children}</h3>
export function SettingsPanel({ onClose }: { onClose: () => void }) {
  return <Sheet title="Settings" onClose={onClose}>
    <H>Sound</H>
    <Choice label="Music" k="programme" options={[['jazz', 'Christmas jazz'], ['peaceful', 'Peaceful instrumentals'], ['orchestral', 'Festive orchestral'], ['ambient', 'Only London']]} />
    <Slider label="Music volume" k="music" min={0} max={1} /><Slider label="City sounds volume" k="ambience" min={0} max={1} /><Toggle label="Mute everything" k="muted" />
    <H>Weather</H>
    <Choice label="Time of day" k="time" options={[['dusk', 'Dusk'], ['evening', 'Evening'], ['night', 'Late night']]} />
    <Slider label="Snowfall" k="snow" min={0} max={1} show={(v) => (v < 0.02 ? 'None' : v < 0.35 ? 'A few flakes' : v < 0.7 ? 'Gentle' : 'Falling thickly')} />
    <Slider label="Mist" k="mist" min={0} max={2.5} show={(v) => (v < 0.4 ? 'Clear' : v < 1.4 ? 'Light' : 'Thick')} />
    <Slider label="Wet streets" k="wet" min={0} max={1} show={(v) => (v < 0.2 ? 'Dry' : v < 0.7 ? 'Damp' : 'Shining')} />
    <H>Looking around</H>
    <Slider label="Mouse sensitivity" k="sensitivity" min={0.2} max={3} show={(v) => v.toFixed(1)} /><Slider label="Field of view" k="fov" min={45} max={85} step={1} show={(v) => `${v}°`} />
    <Toggle label="Invert up and down" k="invertY" /><Toggle label="Gentle walking sway" k="headBob" /><Toggle label="Show control hints" k="hints" />
    <H>Picture</H>
    <Choice label="Quality" k="quality" options={[['auto', 'Automatic'], ['low', 'Low'], ['medium', 'Medium'], ['high', 'High'], ['ultra', 'Ultra']]} />
    <Toggle label="Lower sharpness when it gets slow" k="adaptive" />
    <p className="mt-3 text-[15px] leading-relaxed opacity-75">Automatic picks a level for this computer. If walking feels jerky, choose Low or Medium.</p>
  </Sheet>
}
export function AboutPanel({ onClose }: { onClose: () => void }) {
  const P = ({ children }: { children: React.ReactNode }) => <p className="mb-4 max-w-[62ch] text-[16px] leading-relaxed opacity-90">{children}</p>
  return <Sheet title="About this experience" onClose={onClose}>
    <P>It is half past five on a December evening, and it has just stopped raining. Walk anywhere you like. Ride a bus. Sit on a bench. Nothing is timed and nothing can be lost.</P>
    <P>The streets, buildings and river follow the real map of central London. Tower Bridge has been brought closer, so that you can walk there along the river in one evening. Shop names are invented.</P>
    <H>Controls</H><KEYS />
    <H>Thanks</H>
    <P>Map data © OpenStreetMap contributors and Overture Maps Foundation, under the Open Database Licence (ODbL).</P>
    <P>All carols are traditional melodies out of copyright, newly arranged and recorded for this piece. The full list of sources and licences is in the README and in public/CREDITS.md.</P>
  </Sheet>
}
export function PostcardsPanel({ onClose }: { onClose: () => void }) {
  const cards = useStore((s) => s.postcards), set = useStore((s) => s.set)
  return <Sheet title="Your postcards" onClose={onClose} wide>
    {cards.length ? <ul className="grid gap-6 sm:grid-cols-2">{cards.map((c, i) => { const [place, src] = c.split('|') as [string, string]; return <li key={i} className="paper rounded-[3px] p-2.5 pb-2"><img src={src} alt={`Postcard from ${place}`} className="block w-full rounded-[1px]" /><div className="flex items-baseline justify-between px-1 pt-2"><span className="font-letter text-xl">{place}</span><span className="flex gap-3 text-[14px]"><a className="underline decoration-ink/40 underline-offset-2" href={src} download={`London - ${place}.jpg`}>Save</a><button className="underline decoration-ink/40 underline-offset-2" onClick={() => set({ postcards: cards.filter((_, k) => k !== i) })}>Remove</button></span></div></li> })}</ul>
      : <p className="max-w-[50ch] text-[16px] leading-relaxed opacity-90">Press P anywhere in the city to take a photograph. It will be waiting for you here as a postcard.</p>}
  </Sheet>
}
export const openPanel = (panel: 'settings' | 'about' | 'postcards' | 'none') => { useStore.getState().set({ panel }) }
