export interface ApigeeProduct {
	approvalType?: string;
	attributes?: Attribute[];
	createdAt?: string;
	description?: string;
	displayName?: string;
	environments?: string[];
	lastModifiedAt?: string;
	name?: string;
	operationGroup?: operationGroup; 
	quota?: string;
	quotaInterval?: string;
	quotaTimeUnit?: string;
}

export interface Attribute {
	name?: string;
	value?: string;
    }

export interface operationGroup {
	operationConfigType?: string;
	operationConfigs?: operationConfig[];
    }

export interface operationConfig {
	apiSource?: string;
	operations?: Operation[];
	quota?: Quota; 
}

export interface Operation {
	methods?: string[];
	resource?: string;
}

export interface Quota {
	interval?: string;
	limit?: string;
	timeUnit?: string;
}