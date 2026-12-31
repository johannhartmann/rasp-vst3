// Hosts may flush parameters with no audio buffers while transport is stopped.
        if (v3_param_changes** queues = data->input_params) {
            const int32_t count = v3_cpp_obj(queues)->get_param_count(queues);
            for (int32_t i=0; i<count; ++i) {
                auto** q = v3_cpp_obj(queues)->get_param_data(queues,i);
                if (!q) continue;
                const auto id = v3_cpp_obj(q)->get_param_id(q);
                if (id<kVst3InternalParameterCount || id>=fVst3ParameterCount) continue;
                int32_t offset=0, n=v3_cpp_obj(q)->get_point_count(q);
                double value=0;
                if (n>0 && v3_cpp_obj(q)->get_point(q,n-1,&offset,&value)==V3_OK
                    && value>=0 && value<=1)
                    _setNormalizedPluginParameterValue(id-kVst3InternalParameterCount,value);
            }
        }
