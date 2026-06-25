import { Pipe, PipeTransform, NgModule } from '@angular/core';
import { isString, isUndefined } from '../utils';

@Pipe({
  name: 'Replace',
})

export class ReplacePipe implements PipeTransform {
  transform(input: any, pattern: any, replacement: any): any {
    if (!isString(input) || isUndefined(pattern) || isUndefined(replacement)) {
      return input;
    }

    let regex = new RegExp(pattern, 'g');
    return input.replace(regex, replacement);
  }
}

