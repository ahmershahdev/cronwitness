import { Router } from '@kinvolk/headlamp-plugin/lib';

export const witnessDetailsRoute = 'cronwitness-details';

export function witnessDetailsUrl(namespace: string, name: string, cluster?: string) {
  return Router.createRouteURL(witnessDetailsRoute, { namespace, name, cluster });
}
