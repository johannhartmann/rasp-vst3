// Standalone diagnostic binary. See glass_measure.py for the local trace tap.
use chimera_biomechanics::{Voice, Solver, controls::{Controls, Key::*}};
use std::io::{BufWriter, Write};
fn main() {
    let output = std::env::args().nth(1).unwrap();
    for (register, size, ct) in [("low",17.,10.), ("mid",14.5,35.), ("high",10.,70.)] {
        for (vowel, scan) in [("a",1.), ("u",5.)] {
            for (name, amount) in [("open",0.),("repeat",0.),("medium",55.),("strong",90.)] {
                let mut c = Controls::default();
                for (key,value) in [(FoldLayers,2.),(Scan,scan),(Support,8.5),(CT,ct),
                    (FoldSize,size),(JetWake,0.),(JetLoad,0.),(JetGlottis,0.),(JetMouth,0.),
                    (VenaShimmer,0.),(NaturalVoice,0.),(FalseFolds,amount)] {
                    c.set(key,value);
                }
                let mut v = Voice::with_unit_seed(48000., Solver::Spatial, c, 7);
                v.preview();
                let path = format!("{output}/{register}-{vowel}-{name}.bin");
                let mut file = BufWriter::new(std::fs::File::create(path).unwrap());
                for i in 0..800 {
                    let bend = ((i as f64 - 500.) / 220.).clamp(0.,1.);
                    v.controls.set(CT,ct + 23.*bend);
                    let mut block = [0f32;48];
                    v.render(&mut block);
                    for (row,sample) in v.cycle_trace.drain(..).zip(block) {
                        for value in row.into_iter().chain([sample as f64]) {
                            file.write_all(&value.to_le_bytes()).unwrap();
                        }
                    }
                }
            }
        }
    }
}
