// Included in DPF's process() after resolving the mono buffers. Old projects
// retain the original DPF block boundary behaviour. For the new engine merge
// the sorted VST queues, then let the DSP smooth each target from its offset.
        static_assert(DISTRHO_PLUGIN_NUM_INPUTS==1 && DISTRHO_PLUGIN_NUM_OUTPUTS==1,
                      "Queue handling requires mono buffers");
        if (auto** changes=data->input_params) {
            const int32_t count=v3_cpp_obj(changes)->get_param_count(changes);
            const auto* meters=readMeters(fPlugin.getInstancePointer());
            if (count>0 && meters && !meters->legacy.load(std::memory_order_relaxed)) {
                struct Cursor {
                    v3_param_value_queue** queue=nullptr;
                    int32_t pos=0, size=0, offset=0;
                    double target=0;
                    void advance(int32_t end) noexcept {
                        if (pos>=size || v3_cpp_obj(queue)->get_point(queue,pos++,&offset,&target)!=V3_OK)
                            offset=end;
                    }
                };
                Cursor cursors[whisky_and_cigars::HostCount]{};
                for (auto& cursor:cursors) cursor.offset=data->nframes;
                for (int32_t i=0; i<count; ++i) {
                    auto** queue=v3_cpp_obj(changes)->get_param_data(changes,i);
                    if (!queue) continue;
                    const auto id=v3_cpp_obj(queue)->get_param_id(queue);
                    if (id<kVst3InternalParameterCount || id>=fVst3ParameterCount) continue;
                    auto& cursor=cursors[id-kVst3InternalParameterCount];
                    cursor.queue=queue;
                    cursor.size=std::min<int32_t>(data->nframes,v3_cpp_obj(queue)->get_point_count(queue));
                    cursor.advance(data->nframes);
                }
                for (int32_t frame=0; frame<data->nframes;) {
                    int32_t end=data->nframes;
                    for (unsigned i=0; i<whisky_and_cigars::HostCount; ++i) {
                        auto& cursor=cursors[i];
                        while (cursor.offset<=frame) {
                            if (cursor.offset==frame && cursor.target>=0 && cursor.target<=1)
                                _setNormalizedPluginParameterValue(i,cursor.target);
                            cursor.advance(data->nframes);
                        }
                        end=std::min(end,cursor.offset);
                    }
                    const float* in=inputs[0]+frame;
                    float* out=outputs[0]+frame;
                    fPlugin.run(&in,&out,end-frame);
                    frame=end;
                }
                updateParametersFromProcessing(data->output_params,data->nframes-1);
                return V3_OK;
            }
        }
