"""Exercise the same production leaf/composite executor with small waveforms."""
from submediant.signal_spool import SignalStoreBuilder,SpoolOptions
from submediant.audio_component import BlockOptions
from submediant.performance_spool import BlockGraphExecutor


def render_blocks(component,definition,notes,inputs,frames,block_frames=17):
    options=SpoolOptions(cache_samples=257,chunk_samples=61,read_samples=23)
    with SignalStoreBuilder(options) as writer:
        keys={}
        for port,values in inputs.items():
            keys[port]=('input',port);writer.add(keys[port],values)
        executor=BlockGraphExecutor(writer,options,BlockOptions(block_frames))
        executor.validate(component,definition,notes)
        outputs=executor.run(component,definition,(definition.id,),notes,keys,frames)
        with writer.finish() as store:
            return ({p:store[k][:] for p,k in outputs.items()},
                    {k:store[k][:] for k in store if hasattr(k,'path')})
