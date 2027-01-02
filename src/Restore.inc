// Included inside the private DPF VST3 setState method, on the host control thread.
        std::string record;
        while (record.size() < 2048) {
            char bytes[256];
            const auto previous=record.size();
            int32_t n=0;
            v3_cpp_obj(stream)->read(stream,bytes,std::min<size_t>(sizeof(bytes),2048-previous),&n);
            if (n<=0 || n>256) return V3_INVALID_ARG;
            record.append(bytes,n);
            if (record.find("\xfe\0",previous ? previous-1 : 0,2)!=std::string::npos) break;
        }
        whisky_and_cigars::StateReader decoded;
        const ScopedSafeLocale locale;
        if (!decoded.parse(record) || fParameterCount!=whisky_and_cigars::HostCount) return V3_INVALID_ARG;
        const String mode(decoded.legacy ? "legacy-02" : "independent-1");
        fStateMap["engine"]=mode;
        fPlugin.setState("engine",mode);
        if (connectedToUI) sendStateSetToUI("engine",mode);
        for (uint32_t i=0; i<fParameterCount; ++i) {
            fCachedParameterValues[kVst3InternalParameterBaseCount+i]=decoded.values[i];
            fPlugin.setParameterValue(i,decoded.values[i]);
        }
        const bool componentValuesChanged=true;
